#!/bin/bash

# Exit on error
set -e

# Update and upgrade system packages
echo "Updating and upgrading system packages..."
sudo apt update && sudo apt upgrade -y

# Install required packages
echo "Installing required packages..."
sudo apt install -y ffmpeg curl git

# Clone the DeOldify repository
if [ ! -d "DeOldify" ]; then
    echo "Cloning DeOldify repository..."
    git clone https://github.com/jantic/DeOldify.git DeOldify
else
    echo "DeOldify repository already exists."
fi

# Navigate to the DeOldify directory
cd DeOldify

# Download and install Miniconda
CONDA="$HOME/miniconda3/bin/conda"
if [ -x "$CONDA" ]; then
    echo "Miniconda already installed."
else
    if [ -e "$HOME/miniconda3" ]; then
        echo "Existing Miniconda directory has no working conda executable. Repair or move it before retrying." >&2
        exit 1
    fi
    if [ ! -f "Miniconda3-latest-Linux-x86_64.sh" ]; then
        echo "Downloading Miniconda installer..."
        curl --fail --location -o Miniconda3-latest-Linux-x86_64.sh https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
    else
        echo "Miniconda installer already downloaded."
    fi
    echo "Installing Miniconda..."
    bash Miniconda3-latest-Linux-x86_64.sh -b -p "$HOME/miniconda3"
    rm Miniconda3-latest-Linux-x86_64.sh
fi

# Update PATH and initialize conda
if ! grep -q 'miniconda3/bin' ~/.bashrc; then
    echo "Updating PATH for Miniconda..."
    echo 'export PATH=~/miniconda3/bin:$PATH' | sudo tee -a ~/.bashrc
fi

if ! grep -qF '# >>> conda initialize >>>' "$HOME/.bashrc"; then
    echo "Initializing Conda..."
    "$CONDA" init bash
fi

# Create the conda environment
CONDA_ENVS=$("$CONDA" info --envs)
if printf '%s\n' "$CONDA_ENVS" | awk '$1 == "deoldify" { found = 1 } END { exit !found }'; then
    echo "Conda environment deoldify already exists."
else
    echo "Creating Conda environment..."
    "$CONDA" env create -f environment.yml
fi

# Install Jupyter core
echo "Installing Jupyter core..."
sudo apt install -y jupyter-core

# Download the model file
MODEL_PATH="models/ColorizeArtistic_gen.pth"
# Same model as the existing source, pinned by its published LFS pointer.
MODEL_SHA256="3f750246fa220529323b85a8905f9b49c0e5d427099185334d048fb5b5e22477"
MODEL_URL="https://huggingface.co/spaces/aryadytm/photo-colorization/resolve/2759c4fd4cc78ac38fb9ef9d18805ed7a6b52e34/models/ColorizeArtistic_gen.pth?download=true"
verify_model() {
    printf '%s  %s\n' "$MODEL_SHA256" "$1" | sha256sum --check --status
}
mkdir -p "$(dirname "$MODEL_PATH")"
if [ -e "$MODEL_PATH" ] || [ -L "$MODEL_PATH" ]; then
    if [ ! -f "$MODEL_PATH" ] || ! verify_model "$MODEL_PATH"; then
        echo "Existing model does not match the published checksum. It was left untouched; move it before retrying." >&2
        exit 1
    fi
    echo "Verified model file already exists."
else
    echo "Downloading model file..."
    MODEL_TMP=$(mktemp "${MODEL_PATH}.part.XXXXXX")
    trap 'rm -f -- "$MODEL_TMP"' EXIT
    curl --fail --location "$MODEL_URL" -o "$MODEL_TMP"
    if ! verify_model "$MODEL_TMP"; then
        echo "Downloaded model checksum is incorrect; the final model was not created." >&2
        exit 1
    fi
    mv -n -- "$MODEL_TMP" "$MODEL_PATH"
    if [ -e "$MODEL_TMP" ]; then
        echo "Model destination appeared during download; it was left untouched." >&2
        exit 1
    fi
    trap - EXIT
fi

# Print the contents of the instructions file
echo
if [ -f "run_one_by_one_to_start_first_time.txt" ]; then
    echo "------READ THIS------"
    cat run_one_by_one_to_start_first_time.txt
else
    echo "Instructions file 'run_one_by_one_to_start_first_time.txt' not found."
fi
