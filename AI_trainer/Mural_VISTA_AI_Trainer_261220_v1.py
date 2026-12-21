"""Mural-VISTA AI Trainer · Hedele Zeng · 2026-12-20."""

import csv
import json
import os
import pickle
import random
import re
import time
from datetime import datetime
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
import pyvista as pv
import robust_laplacian
import torch
from scipy.sparse.linalg import eigsh
from scipy.spatial import cKDTree
from torch import nn
from torch.nn import functional as F

SPLITS = ("train", "validation", "test")
COLORS = np.array([[222, 79, 119], [244, 126, 41], [39, 120, 202]], np.uint8)
SEED = 42


# 1. Pair each clipped mesh with its Mural-VISTA folder.
def sample_folder(mesh):
    name = mesh.stem.removesuffix("_clipped")
    return mesh.parent / re.sub(r"_(?:fused|cmle)_gre(?:en)?(?=_noexpand|_expand_|$)", "", name)


def split_data(folder):
    manifest = folder / "manifest.csv"
    groups = {}
    if manifest.exists():
        with manifest.open(encoding="utf-8-sig", newline="") as file:
            rows = list(csv.DictReader(file))
        if not rows or not {"mesh", "split"} <= rows[0].keys():
            raise ValueError("manifest.csv needs mesh and split columns.")
        pairs = [(folder / row["mesh"], row["split"]) for row in rows]
        for (path, _), row in zip(pairs, rows):
            groups[path] = row.get("group")
    else:
        paths = sorted(folder.rglob("*_clipped.ply"))
        pairs = [(p, p.relative_to(folder).parts[0].lower()) for p in paths]
        if not any(part in SPLITS for _, part in pairs):
            pairs = [(p, "") for p in paths]

    # Avoid counting expansion variants twice. Keep related samples together.
    by_group = {}
    seen = set()
    for path, part in pairs:
        key = re.sub(r"_(noexpand|expand_.*)$", "", sample_folder(path).name.lower())
        if key in seen:
            raise ValueError(f"Duplicate sample {key}. Keep one mesh per sample.")
        seen.add(key)
        by_group.setdefault(groups.get(path) or key, []).append((path, part))

    if len(by_group) < 3:
        raise ValueError("Choose a folder with at least three independent labelled meshes.")
    data = {s: [] for s in SPLITS}
    grouped = list(by_group.values())
    random.Random(SEED).shuffle(grouped)
    n = max(1, round(0.15 * len(grouped)))
    for i, group in enumerate(grouped):
        parts = {part for _, part in group}
        if len(parts) != 1:
            raise ValueError("A group occurs in more than one split.")
        part = parts.pop()
        if not part and not manifest.exists():
            part = "test" if i < n else "validation" if i < 2 * n else "train"
        if part not in SPLITS:
            raise ValueError("Use train, validation and test for all splits.")
        data[part].extend(path for path, _ in group)
    if not all(data.values()):
        raise ValueError("Training, validation and test sets must all contain samples.")
    for path, _ in pairs:
        labels = sample_folder(path) / "clipped_mesh.pkl"
        if not path.is_file() or not labels.is_file():
            raise FileNotFoundError(path if not path.is_file() else labels)
    return data


# 2. Match reviewed regions to the original vertices. Only open trusted exports.
def read_labels(path, points):
    with (sample_folder(path) / "clipped_mesh.pkl").open("rb") as file:
        regions = pickle.load(file)

    def match(name):
        return cKDTree(regions[name].points).query(points)[0] < 1e-4

    soma = match("cell_body")
    main_axis = match("cell_body_mainAxis") & ~soma
    branches = match("branches")
    labels = np.full(len(points), -100, dtype=np.int64)
    labels[soma], labels[main_axis], labels[branches] = 0, 1, 2
    labels[branches & (soma | main_axis)] = -100
    if not np.any(labels >= 0):
        raise ValueError(f"No matching labels for {path.name}. Check the mesh and units.")
    return labels


# 3. Geometry and the surface diffusion basis.
def triangle_area(points, faces):
    a, b, c = points[faces].transpose(1, 0, 2)
    return np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2


def surface(path):
    mesh = pv.read(path).triangulate()
    if mesh.n_points < 4 or not mesh.is_all_triangles:
        raise ValueError(f"Expected a triangular surface in {path.name}.")
    reduced = mesh.decimate_pro(max(0, 1 - 5000 / mesh.n_points), preserve_topology=True).clean()
    vertices = np.asarray(reduced.points, dtype=np.float64)
    faces = reduced.faces.reshape(-1, 4)[:, 1:].astype(np.int32)
    scale = np.sqrt(triangle_area(vertices, faces).sum())
    if len(vertices) < 4 or scale <= 0:
        raise ValueError(f"Invalid surface in {path.name}.")
    xyz = (vertices - vertices.mean(0)) / scale
    normals = reduced.compute_normals(cell_normals=False).point_normals
    L, M = robust_laplacian.mesh_laplacian(xyz, faces)
    mass = M.diagonal()
    values, vectors = eigsh(L, k=min(64, len(vertices) - 1), M=M, sigma=-1e-8,
                            v0=np.random.default_rng(SEED).normal(size=len(vertices)))
    values = np.maximum(values, 0)
    times = np.geomspace(1e-4, 1e-1, 8)
    hks = vectors**2 @ np.exp(-values[:, None] * times)
    heat = np.log(np.maximum(hks, 1e-8))
    heat -= np.average(heat, axis=0, weights=mass)
    curvature = np.linalg.norm(L @ xyz, axis=1) / mass
    size = np.full(len(vertices), np.log(scale) / 5)
    # Measure how far the surface moves when smoothed at four scales.
    spectrum = vectors.T @ (mass[:, None] * xyz)
    offsets = []
    for t in (0.0005, 0.002, 0.008, 0.032):
        smooth = vectors @ (np.exp(-values[:, None] * t) * spectrum)
        offsets.append(np.linalg.norm(xyz - smooth, axis=1) / np.sqrt(t))
    features = np.column_stack([xyz, normals, heat, np.log1p(curvature) / 5, size, *offsets])

    inputs = tuple(torch.as_tensor(a, dtype=torch.float32) for a in (features, mass, values, vectors))
    return mesh, vertices, inputs


# 4. DiffusionNet combines local and diffused features at each vertex.
# Spectral blocks adapted from nmwsharp/diffusion-net. See LICENSE-DiffusionNet.txt.
class Segmenter(nn.Module):
    def __init__(self):
        super().__init__()
        self.start = nn.Linear(20, 64)
        self.log_time = nn.Parameter(torch.linspace(-9, -3, 64).repeat(3, 1))
        self.blocks = nn.ModuleList(
            nn.Sequential(nn.Linear(128, 64), nn.ReLU(), nn.Linear(64, 64),
                          nn.ReLU(), nn.Linear(64, 64)) for _ in range(3)
        )
        self.end = nn.Linear(64, 3)

    def forward(self, features, mass, values, vectors):
        x = self.start(features)
        for block, time in zip(self.blocks, self.log_time):
            spectrum = vectors.T @ (mass[:, None] * x)
            decay = torch.exp(-values[:, None] * time.exp())
            diffused = vectors @ (spectrum * decay)
            x = x + block(torch.cat([x, diffused], dim=1))
        return self.end(x)


# 5. Area-weighted Dice. Unlabelled vertices contribute to neither sum.
def dice(predicted, truth, area):
    area = area * (truth >= 0)
    p = predicted[:, None] == np.arange(3)
    t = truth[:, None] == np.arange(3)
    both = area @ (p & t)
    total = area @ p + area @ t
    return float(np.mean(2 * both[total > 0] / total[total > 0]))


def prepare(path):
    mesh, vertices, inputs = surface(path)
    nearest = cKDTree(mesh.points).query(vertices)[1]
    labels = read_labels(path, mesh.points)[nearest]
    if not np.any(labels >= 0):
        raise ValueError(f"No labels after simplification for {path.name}.")
    return (*inputs, torch.from_numpy(labels))


def loss_function(scores, labels, mass, weights):
    valid = labels >= 0
    scores, labels = scores[valid], labels[valid]
    area = mass[valid] / mass[valid].sum()
    ce = F.cross_entropy(scores, labels, weight=weights, reduction="none")
    probability = scores.softmax(1)
    target = F.one_hot(labels, 3).float()
    both = area @ (probability * target)
    total = area @ (probability + target)
    return area @ ce + 1 - ((2 * both + 1e-6) / (total + 1e-6)).mean()


# 6. Select the checkpoint by validation Dice.
def fit(train, validation, output, report, epochs):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    areas = sum(mass @ (y[:, None] == torch.arange(3)).float() for _, mass, _, _, y in train)
    if torch.any(areas <= 0):
        raise ValueError("The training set needs examples of all three regions.")
    weights = areas.rsqrt().to(device)
    weights /= weights.mean()
    model = Segmenter().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.001, weight_decay=0.0001)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, epochs, eta_min=0.0001)
    best, best_epoch = -1, 0
    started = time.perf_counter()
    with (output / "history.csv").open("w", newline="") as file:
        log = csv.writer(file)
        log.writerow(["epoch", "loss", "validation_dice"])
        for epoch in range(1, epochs + 1):
            model.train()
            random.shuffle(train)
            losses = []
            for sample in train:
                x, mass, values, vectors, y = [a.to(device) for a in sample]
                rotation, _ = torch.linalg.qr(torch.randn(3, 3, device=device))
                x = torch.cat([x[:, :3] @ rotation, x[:, 3:6] @ rotation, x[:, 6:]], dim=1)
                scores = model(x, mass, values, vectors)
                loss = loss_function(scores, y, mass, weights)
                optimizer.zero_grad(set_to_none=True)
                loss.backward()
                nn.utils.clip_grad_norm_(model.parameters(), 1, error_if_nonfinite=True)
                optimizer.step()
                losses.append(loss.detach())
            schedule.step()

            model.eval()
            with torch.no_grad():
                scores = []
                for *inputs, y in validation:
                    prediction = model(*(a.to(device) for a in inputs)).argmax(1).cpu().numpy()
                    scores.append(dice(prediction, y.numpy(), inputs[1].numpy()))
            score = float(np.mean(scores))
            log.writerow([epoch, torch.stack(losses).mean().item(), score])
            file.flush()
            if score > best:
                best, best_epoch = score, epoch
                torch.save({"model": model.state_dict()}, output / "model.pt")
            report(f"Epoch {epoch}/{epochs}    Validation Dice {score:.3f}    Best {best:.3f}    {device}")
            if epoch - best_epoch >= 12:
                break
    summary = dict(seconds=time.perf_counter() - started, epochs=epoch, best_epoch=best_epoch,
                   validation_dice=best, train=len(train), validation=len(validation),
                   device=torch.cuda.get_device_name() if device == "cuda" else "CPU",
                   torch=torch.__version__, cuda=torch.version.cuda)
    (output / "training.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


# 7. Use the best validation checkpoint to label new meshes at full resolution.
def load_model(checkpoint):
    saved = torch.load(checkpoint, weights_only=True, map_location="cpu")
    model = Segmenter()
    model.load_state_dict(saved["model"])
    return model.eval()


@torch.no_grad()
def predict(path, model):
    mesh, vertices, inputs = surface(path)
    nearest = cKDTree(vertices).query(mesh.points)[1]
    labels = model(*inputs).argmax(1).numpy()[nearest]
    mesh.point_data["AI_label"] = labels.astype(np.int32)
    mesh.point_data["AI_RGB"] = COLORS[labels]
    mesh.set_active_scalars("AI_RGB")
    return mesh


def train_model(folder, output, report=print, epochs=60):
    random.seed(SEED)
    torch.manual_seed(SEED)
    torch.set_num_threads(4)
    data = split_data(folder)
    output.mkdir(parents=True, exist_ok=False)
    with (output / "split.csv").open("w", newline="", encoding="utf-8-sig") as file:
        log = csv.writer(file)
        log.writerow(["mesh", "split"])
        for part, paths in data.items():
            log.writerows((p.resolve(), part) for p in paths)
    counts = "    ".join(f"{name.capitalize()} {len(paths)}" for name, paths in data.items())

    def prepare_set(part):
        samples = []
        for i, path in enumerate(data[part], 1):
            report(f"{counts}    Preparing {part} {i}/{len(data[part])}")
            samples.append(prepare(path))
        return samples

    fit(prepare_set("train"), prepare_set("validation"), output, report, epochs)
    model = load_model(output / "model.pt")
    scores = []
    with (output / "test.csv").open("w", newline="", encoding="utf-8-sig") as file:
        log = csv.writer(file)
        log.writerow(["prediction", "mean_dice"])
        for i, path in enumerate(data["test"], 1):
            report(f"Testing {i}/{len(data['test'])}")
            mesh = predict(path, model)
            name = f"test_{i:03d}.vtp"
            mesh.save(output / name)
            truth = read_labels(path, mesh.points)
            faces = mesh.faces.reshape(-1, 4)[:, 1:]
            area = triangle_area(mesh.points, faces)
            mass = np.bincount(faces.ravel(), np.repeat(area / 3, 3), minlength=mesh.n_points)
            scores.append(dice(mesh["AI_label"], truth, mass))
            log.writerow([name, scores[-1]])
    return f"{counts}    Mean test Dice {np.mean(scores):.3f}"


# 8. Train, segment and inspect results without writing code.
def segment_files(paths, checkpoint, output, report=print):
    torch.set_num_threads(4)
    model = load_model(checkpoint)
    output.mkdir(parents=True, exist_ok=False)
    for i, path in enumerate(paths, 1):
        report(f"Segmenting mesh {i}/{len(paths)}")
        predict(path, model).save(output / f"{i:03d}_{path.stem}_AI.vtp")
    return f"Segmented {len(paths)} meshes." if len(paths) != 1 else "Segmented one mesh."


def start_gui():
    import tkinter as tk
    from queue import SimpleQueue
    from threading import Thread
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title("Mural-VISTA  |  AI Trainer")
    panel = ttk.Frame(root, padding=22)
    panel.pack(fill="both", expand=True)
    panel.columnconfigure(1, weight=1)
    messages = SimpleQueue()
    status = tk.StringVar(value="Ready")
    last_folder = None

    def run(task):
        nonlocal last_folder
        folder = filedialog.askdirectory(title="Where should the new results folder be saved?")
        if not folder:
            return
        last_folder = Path(folder) / datetime.now().strftime("AI_%Y%m%d_%H%M%S")

        def work():
            try:
                result = task(last_folder, lambda text: messages.put(("progress", text)))
                messages.put(("done", result))
            except Exception as error:
                messages.put(("error", str(error)))

        for button in buttons:
            button.state(["disabled"])
        status.set("Checking files…")
        progress.start()
        Thread(target=work, daemon=True).start()
        root.after(100, check_progress)

    def check_progress():
        while not messages.empty():
            kind, text = messages.get()
            if kind == "progress":
                status.set(text)
                continue
            progress.stop()
            for button in buttons:
                button.state(["!disabled"])
            if kind == "error":
                status.set("Stopped. Check the selected files.")
                messagebox.showerror("AI Trainer", text)
            else:
                status.set(text)
                messagebox.showinfo("Results saved", f"{text}\n\n{last_folder}")
            return
        root.after(100, check_progress)

    def train():
        folder = filedialog.askdirectory(title="Choose your reviewed Mural-VISTA exports")
        if folder:
            run(lambda out, report: train_model(Path(folder), out, report))

    def segment():
        model = filedialog.askopenfilename(title="Choose a trained model", initialdir=last_folder,
                                          filetypes=[("Trainer model", "*.pt")])
        if model:
            paths = filedialog.askopenfilenames(title="Select one or more unlabelled meshes",
                                                filetypes=[("PLY meshes", "*.ply")])
            if paths:
                run(lambda out, report: segment_files(list(map(Path, paths)), Path(model), out, report))

    def view():
        path = filedialog.askopenfilename(title="View a segmented mesh", initialdir=last_folder,
                                         filetypes=[("Segmented mesh", "*.vtp")])
        if not path:
            return
        try:
            mesh = pv.read(path)
            if "AI_RGB" not in mesh.point_data:
                raise ValueError("Choose a VTP saved by AI Trainer.")
            plot = pv.Plotter(title=Path(path).name)
            plot.set_background("white")
            plot.add_mesh(mesh, scalars="AI_RGB", rgb=True, smooth_shading=True)
            legend = list(zip(("Soma", "Main axis", "Branches"), COLORS.tolist()))
            plot.add_legend(legend, bcolor="white", face="circle")
            plot.show()
        except Exception as error:
            messagebox.showerror("Cannot view mesh", str(error))

    def close():
        if not buttons[0].instate(["disabled"]) or messagebox.askyesno(
                "Stop this run?", "Closing the window will interrupt the current run. Close anyway?"):
            root.destroy()

    ttk.Label(panel, text="AI Trainer", font=("Segoe UI", 19, "bold"), foreground="#143653"
              ).grid(row=0, columnspan=2, sticky="w")
    ttk.Label(panel, text="3D mesh segmentation   ·   " +
              (torch.cuda.get_device_name() if torch.cuda.is_available() else "CPU")
              ).grid(row=1, columnspan=2, sticky="w", pady=(0, 14))
    buttons = []
    for row, (title, description, action) in enumerate([
        ("Train model", "Learn from your reviewed Mural-VISTA exports.", train),
        ("Segment meshes", "Apply a saved model to one or more PLY files.", segment),
        ("View result", "Rotate and inspect a segmented 3D mesh.", view),
    ], 2):
        button = ttk.Button(panel, text=title, command=action, width=20, padding=6)
        button.grid(row=row, column=0, sticky="ew", pady=4)
        buttons.append(button)
        ttk.Label(panel, text=description).grid(row=row, column=1, sticky="w", padx=(14, 0))
    ttk.Label(panel, text="Only open trusted training folders. Their pickle files can run code.",
              foreground="#645C51").grid(row=5, columnspan=2, sticky="w", pady=(14, 6))
    progress = ttk.Progressbar(panel, mode="indeterminate")
    progress.grid(row=6, columnspan=2, sticky="ew", pady=6)
    ttk.Label(panel, textvariable=status, foreground="#00776B").grid(row=7, columnspan=2, sticky="w")
    root.protocol("WM_DELETE_WINDOW", close)
    root.mainloop()


if __name__ == "__main__":
    start_gui()
