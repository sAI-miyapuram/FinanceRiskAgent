# 🎮 Windows GPU Setup for Local Fine-Tuning

Since you have a GPU, we can significantly accelerate both **dataset generation** (5x-10x faster) and **model training** (LoRA).

## 1. Speed Up Dataset Generation (Ollama + GPU)
Your current `llama3` teacher is running on the **CPU**. To move it to the GPU:
1.  **Check NVIDIA Drivers**: Ensure you have the latest drivers from [nvidia.com](https://www.nvidia.com/Download/index.aspx).
2.  **Restart Ollama**: Close Ollama completely from the system tray and restart it. 
3.  **Verify**: Run `ollama ps` and look for `100% GPU` in the Processor column.
    *   *If it still says CPU, you may need to install the [CUDA Toolkit](https://developer.nvidia.com/cuda-downloads) (v12.x recommended).*

## 2. Setup Local Training Environment
To run `unsloth` on Windows, your Python environment needs the CUDA versions of `torch` and `bitsandbytes`.

**Run these commands in your virtual environment (`venv`):**

```powershell
# 1. Uninstall any CPU-only torch
pip uninstall torch torchvision torchaudio -y

# 2. Install Torch with CUDA 12.1 support
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121

# 3. Install Unsloth & Windows-specific requirements
pip install "unsloth[colab-new] @ git+https://github.com/unslothai/unsloth.git"
pip install bitsandbytes

# 4. For Windows, we often need the compiled bitsandbytes for Windows
pip install https://github.com/jllllll/bitsandbytes-windows-webui/releases/download/wheels/bitsandbytes-0.41.1-py3-none-win_amd64.whl
```

## 3. Run Training Locally
Once the environment is set up:
1.  Ensure you have at least 20-50 samples in `finetune/data/risk_analysis_train.jsonl`.
2.  Run the training script:
    ```powershell
    python finetune/train_lora.py
    ```

## 📈 Performance Gains
| Task | CPU (Current) | GPU (Expected) |
| :--- | :--- | :--- |
## 4. Verify Your Setup
Run this command to confirm Python can see your GPU:
```powershell
python -c "import torch; print('CUDA Ready:', torch.cuda.is_available())"
```
If this returns `True`, you are ready for liftoff! 🚀
