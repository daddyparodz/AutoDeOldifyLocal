
# AutoDeOldifyLocal

Automatic silent installer scripts for setting up DeOldify on Jupyter Lab.

**With this installer, you get a fully operational Jupyter Lab environment that you can also use for other projects.**

## Setup Instructions

**Important: Do not run these commands as root.**

1. **Clone the repository:**
    ```bash
    git clone https://github.com/daddyparodz/AutoDeOldifyLocal.git
    cd AutoDeOldifyLocal
    ```

2. **Make the scripts executable:**
    ```bash
    sudo chmod +x *.sh
    ```

3. **Run the setup scripts:**
    ```bash
    ./fix.sh
    ./setup.sh
    ```
    **Note:** `fix.sh` is designed for WSL (tested on Ubuntu 20.04.3 LTS). If you don't have WSL (Windows Subsystem for Linux) installed yet, run `wsl --install` in a command prompt / PowerShell window with admin rights.

### Safe repeat runs

Setup reuses an existing executable Miniconda installation and the exact
`deoldify` environment instead of trying to recreate them. The original
ColorizeArtistic model is checked against its
[published LFS checksum](https://huggingface.co/spaces/aryadytm/photo-colorization/commit/2759c4fd4cc78ac38fb9ef9d18805ed7a6b52e34).
A new model is downloaded to a temporary file and only published after a
successful checksum check. If an existing model doesn't match, setup stops and
leaves it untouched; move it somewhere safe before retrying.

Synthetic regression: `python3 -B tests/test_setup_blocks.py`. It evaluates
only isolated setup blocks with fake commands and files, not a real installer,
package manager, clone, network download, or model.

## Post-Setup Instructions

After completing the setup, run the following commands **from a new shell**:

1. **Navigate to the DeOldify directory:**
    ```bash
    cd DeOldify
    ```

2. **Activate the Conda environment:**
    ```bash
    conda activate deoldify
    ```

3. **Generate Jupyter server configuration:**
    ```bash
    jupyter server --generate-config
    ```

4. **Start Jupyter Lab:**
    ```bash
    jupyter lab
    ```

**Note:** If the `conda` command is not recognized, use the full path to Conda:
```bash
~/miniconda3/bin/conda activate deoldify
```

**Important:** Do not execute the first two cells in the `.ipynb` file, as you have already cloned the DeOldify repository and navigated to it.

## Restarting the Server

If you need to restart the server and encounter an error related to Tornado version, resolve it by running:
```bash
pip3 install tornado --upgrade
```

Then, start Jupyter Lab again (make sure you are in the DeOldify directory) with:
```bash
conda activate deoldify
jupyter lab
```

---

If you encounter any issues, please open an issue and I'll assist you. Thanks.
