from .hf_uploader import HF_Folder_Uploader

# This is what ComfyUI looks for
NODE_CLASS_MAPPINGS = {
    "HF_Folder_Uploader": HF_Folder_Uploader
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "HF_Folder_Uploader": "🤗 Hugging Face Folder Uploader"
}

__all__ = ['NODE_CLASS_MAPPINGS', 'NODE_DISPLAY_NAME_MAPPINGS']