import cv2
import numpy as np
from PIL import Image
import imutils
from skimage import restoration


class ImagePreprocessor:
    def __init__(self, config=None):
        self.config = config or {
            'max_width': 1920,
            'max_height': 1080,
            'denoise_strength': 10,
            'sharpen_kernel_size': 3,
            'contrast_alpha': 1.2,
            'brightness_beta': 10
        }

    def preprocess(self, image_path, output_path=None):
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"无法读取图像文件: {image_path}")

        preprocessed = self.resize_image(img)
        preprocessed = self.correct_illumination(preprocessed)
        preprocessed = self.denoise_image(preprocessed)
        preprocessed = self.sharpen_image(preprocessed)
        preprocessed = self.correct_distortion(preprocessed)
        preprocessed = self.enhance_contrast(preprocessed)

        if output_path:
            cv2.imwrite(output_path, preprocessed)

        return preprocessed

    def resize_image(self, img):
        h, w = img.shape[:2]
        max_w = self.config.get('max_width', 1920)
        max_h = self.config.get('max_height', 1080)

        if w > max_w or h > max_h:
            scale = min(max_w / w, max_h / h)
            new_w = int(w * scale)
            new_h = int(h * scale)
            return cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
        return img

    def correct_illumination(self, img):
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)

        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        l_equalized = clahe.apply(l)

        limg = cv2.merge((l_equalized, a, b))
        result = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)

        return result

    def denoise_image(self, img):
        strength = self.config.get('denoise_strength', 10)
        denoised = cv2.fastNlMeansDenoisingColored(
            img, None, strength, strength, 7, 21
        )
        return denoised

    def sharpen_image(self, img):
        kernel_size = self.config.get('sharpen_kernel_size', 3)
        sigma = 1.0
        amount = 1.5

        blurred = cv2.GaussianBlur(img, (kernel_size, kernel_size), sigma)
        sharpened = cv2.addWeighted(img, 1 + amount, blurred, -amount, 0)

        return sharpened

    def correct_distortion(self, img):
        h, w = img.shape[:2]
        map1, map2 = self._get_undistortion_maps(w, h)
        undistorted = cv2.remap(img, map1, map2, cv2.INTER_LINEAR)
        return undistorted

    def _get_undistortion_maps(self, width, height):
        k1 = -0.05
        k2 = 0.01
        p1 = 0.0
        p2 = 0.0

        fx = width
        fy = height
        cx = width / 2
        cy = height / 2

        camera_matrix = np.array([
            [fx, 0, cx],
            [0, fy, cy],
            [0, 0, 1]
        ], dtype=np.float32)

        dist_coeffs = np.array([k1, k2, p1, p2], dtype=np.float32)

        new_camera_matrix, roi = cv2.getOptimalNewCameraMatrix(
            camera_matrix, dist_coeffs, (width, height), 0, (width, height)
        )

        map1, map2 = cv2.initUndistortRectifyMap(
            camera_matrix, dist_coeffs, None,
            new_camera_matrix, (width, height), cv2.CV_32FC1
        )

        return map1, map2

    def enhance_contrast(self, img):
        alpha = self.config.get('contrast_alpha', 1.2)
        beta = self.config.get('brightness_beta', 10)

        adjusted = cv2.convertScaleAbs(img, alpha=alpha, beta=beta)
        return adjusted

    def estimate_blur(self, img):
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        variance = laplacian.var()
        return variance

    def estimate_noise(self, img):
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        patch_size = 64
        std_devs = []

        for i in range(0, h - patch_size, patch_size // 2):
            for j in range(0, w - patch_size, patch_size // 2):
                patch = gray[i:i + patch_size, j:j + patch_size]
                std_devs.append(np.std(patch))

        avg_noise = np.mean(std_devs) if std_devs else 0
        return avg_noise

    def get_image_info(self, img):
        h, w = img.shape[:2]
        blur_score = self.estimate_blur(img)
        noise_score = self.estimate_noise(img)

        return {
            'width': w,
            'height': h,
            'blur_score': blur_score,
            'noise_score': noise_score,
            'is_blurry': blur_score < 100,
            'is_noisy': noise_score > 30
        }
