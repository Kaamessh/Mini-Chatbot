RPJ Chatbot (Mini-Chatbot)

Overview
- Purpose: End-to-end chatbot stack around a RedPajama-based model with a React (Vite) frontend, FastAPI backend, Gradio demo, and QLoRA training utilities.
- Key paths: see backend, frontend, and Gradio entry points below. Large model artifacts are ignored in git to keep the repo lightweight.

Repo Structure
- backend/: FastAPI server that wraps text generation
- frontend/: Vite + React UI
- gradio_app.py: Minimal Gradio UI for the merged model
- serve_gradio.py: Gradio using base + LoRA adapter
- Dockerfile.serve: Runtime image for serving
- Dockerfile.train: Runtime image for training
- train_qlora.py: QLoRA training script
- data/: JSONL datasets (ignored by default)
- merged_fp32_offload/, merged_redpajama/, lora_output/: model weights/artifacts (ignored)

Quick Start
Option A — Gradio (quickest demo)
1) Recommended via Docker (avoids path tweaks):

   PowerShell
   docker build -f Dockerfile.serve -t rpj-serve .
   docker run --rm --gpus all -p 7860:7860 -v ${PWD}:/workspace rpj-serve python gradio_app.py

   cmd
   docker build -f Dockerfile.serve -t rpj-serve .
   docker run --rm --gpus all -p 7860:7860 -v %cd%:/workspace rpj-serve python gradio_app.py

   - Open http://localhost:7860
   - gradio_app.py expects the model at /workspace/merged_fp32_offload

2) Local Python (if GPU/CPU env is ready):
   - Install deps: pip install -r requirements.txt
   - Ensure the model directory path matches MODEL_PATH in gradio_app.py (defaults to /workspace/merged_fp32_offload). For local runs you can set it to merged_fp32_offload.
   - Run: python gradio_app.py

Option B — Frontend + FastAPI backend
Backend
- The backend loads a causal LM from a local path in backend/server.py. By default it’s set to /workspace/merged_fp32_offload for Docker. For local runs, change MODEL_DIR to merged_fp32_offload (or your absolute path).
- Install deps:

  pip install -r requirements.txt
  pip install fastapi uvicorn

- Start the API:

  uvicorn backend.server:app --host 0.0.0.0 --port 8000

Frontend
- Requires Node.js 18+.

  cd frontend
  npm install
  npm run dev

- Open http://localhost:5173 (CORS allowed in backend for Vite default ports).

Option C — Serve LoRA adapter (Gradio)
- serve_gradio.py loads the base model together with a LoRA adapter from /workspace/lora_output by default.
- Run in Docker as in Option A, or locally after ensuring GPU/torch are installed and paths match your filesystem.

Training (QLoRA)
- See train_qlora.py and data/*.jsonl. The repo ignores large data by default—place your training/val JSONL under data/ and adjust the script args as needed.
- Typical flow: prepare dataset → run QLoRA training → merge/export weights → serve via Gradio or FastAPI.

Model Files and Paths
- The code assumes Docker-style paths (/workspace/...). For local runs, change the constants in:
  - gradio_app.py (MODEL_PATH)
  - backend/server.py (MODEL_DIR)
- Keep large model files out of git; use Git LFS, releases, or external storage if you need to share them.

Why “ignore large artifacts”?
- The .gitignore excludes virtualenvs, node_modules, model weights, and training outputs to keep the repo small and fast.
- If you need to include specific files (e.g., small sample datasets), remove/override patterns in .gitignore or use Git LFS for big binaries.

Troubleshooting
- Missing FastAPI/uvicorn: pip install fastapi uvicorn
- Transformers/torch GPU mismatch: ensure CUDA toolchain and torch build match your GPU/driver.
- Port clashes: change ports in uvicorn or Vite (frontend/vite.config.js).

License
- Add a LICENSE file if you intend to distribute. Currently unspecified.
