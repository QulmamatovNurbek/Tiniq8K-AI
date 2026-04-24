import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


class BaseConfig:
    SECRET_KEY = os.environ.get("SECRET_KEY", "tiniq8k-ultra-secure-secret-2026")
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50 MB
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    OUTPUT_FOLDER = os.path.join(BASE_DIR, "outputs")
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "bmp", "tiff", "gif"}
    # Real-ESRGAN model config
    REALESRGAN_MODEL = os.environ.get("REALESRGAN_MODEL", "RealESRGAN_x4plus")
    TARGET_WIDTH = 7680  # 8K UHD
    TARGET_HEIGHT = 4320
    MAX_PASSES = 3        # max upscale passes
    TILE_SIZE = 512       # tile processing for large images
    SEND_FILE_MAX_AGE_DEFAULT = 0  # disable caching during dev


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    TESTING = False


class ProductionConfig(BaseConfig):
    DEBUG = False
    TESTING = False
    # Tighter limits in production
    MAX_CONTENT_LENGTH = 30 * 1024 * 1024


class TestingConfig(BaseConfig):
    DEBUG = True
    TESTING = True


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}
