import os
import time
import shutil
import zipfile
from huggingface_hub import HfApi
from comfy.utils import ProgressBar

# --------------------------------------------------------------------------------
# NODE 1: The Zipper
# Zips a target folder and saves it to a temporary path, ready for uploading
# --------------------------------------------------------------------------------
class Folder_Zipper:
    def __init__(self):
        pass

    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "folder_path": ("STRING", {"default": "X:/path/to/folder_to_zip"}),
                "zip_name": ("STRING", {"default": "archive"}),
            },
            # Optional trigger to wait for generation/training to finish
            "optional": {
                "trigger_signal": ("*", {}), 
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("zipped_folder_path",)
    FUNCTION = "zip_folder"
    CATEGORY = "HuggingFace/Tools"

    def zip_folder(self, folder_path, zip_name, trigger_signal=None):
        if not os.path.exists(folder_path):
            raise FileNotFoundError(f"Folder not found: {folder_path}")

        # Create a specific output directory for zips to avoid mess
        output_dir = os.path.join(folder_paths.get_output_directory(), "hf_zips")
        os.makedirs(output_dir, exist_ok=True)
        
        zip_filename = f"{zip_name}.zip"
        zip_file_path = os.path.join(output_dir, zip_filename)

        print(f"Zipping '{folder_path}' to '{zip_file_path}'...")
        
        # Create the Zip
        with zipfile.ZipFile(zip_file_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(folder_path):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, folder_path)
                    zipf.write(file_path, arcname)
        
        print("Zipping complete.")
        
        # The Uploader expects a FOLDER path, not a file path. 
        # So we return the folder where the zip lives.
        return (output_dir,)

# --------------------------------------------------------------------------------
# NODE 2: The Uploader
# Uploads whatever is inside the 'folder_path' to Hugging Face
# --------------------------------------------------------------------------------
class HF_Folder_Uploader:
    def __init__(self):
        pass

    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "folder_path": ("STRING", {"forceInput": True}), # Can connect from Zipper or manually
                "repo_id": ("STRING", {"default": "username/repo_name"}),
                "hf_token": ("STRING", {"default": "", "multiline": False}),
                "repo_type": (["model", "dataset", "space"],),
                "create_new_repo": ("BOOLEAN", {"default": False, "label_on": "Create New", "label_off": "Use Existing"}),
                "commit_message": ("STRING", {"default": "Upload via ComfyUI"}),
            },
            "optional": {
                # connect your SaveImage or TrainModel output here!
                "trigger_signal": ("*", {}), 
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("url",)
    FUNCTION = "upload_to_hf"
    CATEGORY = "HuggingFace"
    OUTPUT_NODE = True

    def upload_to_hf(self, folder_path, repo_id, hf_token, repo_type, create_new_repo, commit_message, trigger_signal=None):
        # 1. Validation
        if not os.path.isdir(folder_path):
            raise FileNotFoundError(f"The folder '{folder_path}' does not exist.")
        
        if not hf_token.strip():
            raise ValueError("Please provide a valid Hugging Face Write Token.")

        api = HfApi(token=hf_token)

        # 2. Create Repo if requested
        if create_new_repo:
            try:
                print(f"Creating new {repo_type} repository: {repo_id}...")
                api.create_repo(repo_id=repo_id, repo_type=repo_type, exist_ok=True)
            except Exception as e:
                print(f"Error creating repo: {e} (Proceeding in case it already exists)")

        # 3. Prepare for Upload
        files_to_upload = []
        for root, dirs, files in os.walk(folder_path):
            for file in files:
                file_path = os.path.join(root, file)
                path_in_repo = os.path.relpath(file_path, folder_path)
                files_to_upload.append((file_path, path_in_repo))

        total_files = len(files_to_upload)
        print(f"Found {total_files} files to upload.")

        pbar = ProgressBar(total_files)
        start_time = time.time()
        total_bytes = 0
        
        # 4. Upload Loop
        for i, (local_path, repo_path) in enumerate(files_to_upload):
            file_size = os.path.getsize(local_path)
            total_bytes += file_size
            
            try:
                api.upload_file(
                    path_or_fileobj=local_path,
                    path_in_repo=repo_path,
                    repo_id=repo_id,
                    repo_type=repo_type,
                    commit_message=commit_message
                )
            except Exception as e:
                print(f"Failed to upload {repo_path}: {e}")

            pbar.update(1)
            
            elapsed_time = time.time() - start_time
            if elapsed_time > 0:
                speed_mbps = (total_bytes / (1024 * 1024)) / elapsed_time
                print(f"Progress: {i+1}/{total_files} | Speed: {speed_mbps:.2f} MB/s")

        # 5. Finalize
        base_url = f"https://huggingface.co/{repo_id}"
        if repo_type == "dataset":
            base_url = f"https://huggingface.co/datasets/{repo_id}"
        elif repo_type == "space":
            base_url = f"https://huggingface.co/spaces/{repo_id}"

        return {"ui": {"text": [base_url]}, "result": (base_url,)}

# Necessary imports for folder paths
import folder_paths

# Registration
NODE_CLASS_MAPPINGS = {
    "HF_Folder_Uploader": HF_Folder_Uploader,
    "Folder_Zipper": Folder_Zipper
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "HF_Folder_Uploader": "🤗 Hugging Face Folder Uploader",
    "Folder_Zipper": "📦 Folder Zipper"
}