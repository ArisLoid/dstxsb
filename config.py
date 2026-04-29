import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
OUTPUT_FOLDER = os.path.join(BASE_DIR, 'static', 'outputs')

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp', 'gif'}
MAX_CONTENT_LENGTH = 16 * 1024 * 1024

ECOMMERCE_PLATFORMS = {
    'taobao': {
        'name': '淘宝',
        'search_url': 'https://s.taobao.com/search',
        'base_url': 'https://item.taobao.com'
    },
    'tmall': {
        'name': '天猫',
        'search_url': 'https://list.tmall.com/search_product.htm',
        'base_url': 'https://detail.tmall.com'
    },
    'jd': {
        'name': '京东',
        'search_url': 'https://search.jd.com/Search',
        'base_url': 'https://item.jd.com'
    },
    'pdd': {
        'name': '拼多多',
        'search_url': 'https://search.pinduoduo.com/goods/search',
        'base_url': 'https://mobile.yangkeduo.com/goods.html'
    }
}

ANNOY_INDEX_SIZE = 128
ANNOY_TREES = 10
ANNOY_SEARCH_K = 100

OCR_LANG = 'ch'
OCR_USE_GPU = False

IMAGE_PREPROCESS = {
    'max_width': 1920,
    'max_height': 1080,
    'denoise_strength': 10,
    'sharpen_kernel_size': 3,
    'contrast_alpha': 1.2,
    'brightness_beta': 10
}
