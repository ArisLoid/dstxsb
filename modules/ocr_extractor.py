import cv2
import numpy as np
import re
from typing import List, Dict, Tuple, Optional


class OCRExtractor:
    def __init__(self, lang: str = 'ch', use_gpu: bool = False):
        self.lang = lang
        self.use_gpu = use_gpu
        self.ocr_engine = None
        self._init_ocr()

    def _init_ocr(self):
        try:
            from paddleocr import PaddleOCR
            self.ocr_engine = PaddleOCR(
                use_angle_cls=True,
                lang=self.lang,
                use_gpu=self.use_gpu,
                show_log=False
            )
        except ImportError:
            print("警告: PaddleOCR未安装，将使用备用模式")
            self.ocr_engine = None

    def extract_text(self, image: np.ndarray) -> List[Dict]:
        if self.ocr_engine is None:
            return self._fallback_ocr(image)

        result = self.ocr_engine.ocr(image, cls=True)
        extracted = []

        if result is not None and len(result) > 0:
            for line in result[0]:
                if line is None:
                    continue
                box, (text, confidence) = line
                extracted.append({
                    'text': text,
                    'confidence': confidence,
                    'box': box,
                    'bbox': self._box_to_bbox(box)
                })

        return extracted

    def _fallback_ocr(self, image: np.ndarray) -> List[Dict]:
        try:
            import pytesseract
            from PIL import Image
            pil_img = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            text = pytesseract.image_to_string(pil_img, lang='chi_sim+eng')
            
            return [{
                'text': text,
                'confidence': 0.5,
                'box': None,
                'bbox': (0, 0, image.shape[1], image.shape[0])
            }] if text.strip() else []
        except ImportError:
            return []

    def _box_to_bbox(self, box) -> Tuple[int, int, int, int]:
        if box is None:
            return (0, 0, 0, 0)
        x_coords = [int(p[0]) for p in box]
        y_coords = [int(p[1]) for p in box]
        x1, x2 = min(x_coords), max(x_coords)
        y1, y2 = min(y_coords), max(y_coords)
        return (x1, y1, x2 - x1, y2 - y1)

    def extract_product_info(self, ocr_results: List[Dict]) -> Dict:
        all_text = ' '.join([r['text'] for r in ocr_results])
        
        product_info = {
            'brand': self._extract_brand(all_text, ocr_results),
            'product_name': self._extract_product_name(all_text, ocr_results),
            'specs': self._extract_specs(all_text, ocr_results),
            'price': self._extract_price(all_text, ocr_results),
            'color': self._extract_color(all_text, ocr_results),
            'size': self._extract_size(all_text, ocr_results),
            'model': self._extract_model(all_text, ocr_results),
            'keywords': self._extract_keywords(all_text, ocr_results),
            'all_text': all_text
        }

        return product_info

    def _extract_brand(self, text: str, ocr_results: List[Dict]) -> Optional[str]:
        brand_patterns = [
            r'(?:品牌|牌子):?\s*([\u4e00-\u9fa5a-zA-Z0-9]+)',
            r'(?:Brand|品牌)\s*[:：]\s*([\u4e00-\u9fa5a-zA-Z0-9]+)',
        ]
        
        for pattern in brand_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        
        common_brands = [
            '苹果', 'Apple', '华为', 'HUAWEI', '小米', 'MI', 'Redmi', '红米',
            '三星', 'Samsung', 'OPPO', 'vivo', '荣耀', 'Honor', '一加', 'OnePlus',
            '联想', 'Lenovo', '戴尔', 'DELL', '惠普', 'HP', '华硕', 'ASUS',
            '宏碁', 'Acer', '微软', 'Microsoft', '索尼', 'SONY', 'LG', '格力',
            '美的', '海尔', '西门子', 'Bosch', '博世', '飞利浦', 'Philips',
            '松下', 'Panasonic', '日立', 'Hitachi', '东芝', 'Toshiba', '雅马哈',
            '卡西欧', 'CASIO', '尼康', 'Nikon', '佳能', 'Canon', '索尼', 'SONY'
        ]
        
        for brand in common_brands:
            if brand in text or brand.lower() in text.lower():
                return brand
        
        return None

    def _extract_product_name(self, text: str, ocr_results: List[Dict]) -> Optional[str]:
        keywords = self._extract_keywords(text, ocr_results)
        if keywords and len(keywords) > 0:
            return ' '.join(keywords[:5])
        return None

    def _extract_specs(self, text: str, ocr_results: List[Dict]) -> Dict:
        specs = {}
        
        patterns = {
            'memory': r'(\d+\s*[Gg][Bb])\s*(?:内存|RAM)',
            'storage': r'(\d+\s*[GgTt][Bb])\s*(?:存储|ROM|硬盘)',
            'screen_size': r'(\d+\.?\d*)\s*(?:英寸|寸|inch)',
            'resolution': r'(\d+)\s*[xX×]\s*(\d+)\s*(?:分辨率|px)',
            'battery': r'(\d+)\s*mAh\s*(?:电池)?',
            'weight': r'(\d+\.?\d*)\s*(?:kg|千克|g|克)',
            'processor': r'(?:处理器|CPU)[:：\s]*([\u4e00-\u9fa5a-zA-Z0-9\-]+)',
        }
        
        for key, pattern in patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                if key == 'resolution':
                    specs[key] = f"{match.group(1)} x {match.group(2)}"
                else:
                    specs[key] = match.group(1)
        
        return specs

    def _extract_price(self, text: str, ocr_results: List[Dict]) -> Optional[str]:
        price_patterns = [
            r'(?:¥|￥|元|价格|Price)[:：\s]*(\d+(?:\.\d{1,2})?)',
            r'(\d+(?:\.\d{1,2})?)\s*(?:元|￥|¥)',
            r'(\d+\.?\d*)\s*(?:RMB|CNY)',
        ]
        
        for pattern in price_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)
        
        return None

    def _extract_color(self, text: str, ocr_results: List[Dict]) -> Optional[str]:
        colors = [
            '黑色', '白色', '红色', '蓝色', '绿色', '黄色', '紫色', '粉色',
            '橙色', '灰色', '银色', '金色', '棕色', '米色', '青色',
            'black', 'white', 'red', 'blue', 'green', 'yellow', 'purple',
            'pink', 'orange', 'gray', 'silver', 'gold', 'brown', 'beige'
        ]
        
        for color in colors:
            if color in text or color.lower() in text.lower():
                return color
        
        return None

    def _extract_size(self, text: str, ocr_results: List[Dict]) -> Optional[str]:
        size_patterns = [
            r'(\d+\.?\d*)\s*(?:英寸|寸|inch)',
            r'尺寸[:：\s]*([\d\.\u4e00-\u9fa5a-zA-Z]+)',
            r'Size[:：\s]*([\d\.a-zA-Z]+)',
        ]
        
        for pattern in size_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return None

    def _extract_model(self, text: str, ocr_results: List[Dict]) -> Optional[str]:
        model_patterns = [
            r'(?:型号|Model|款)[:：\s]*([\u4e00-\u9fa5a-zA-Z0-9\-]+)',
            r'([A-Z]{2,4}\s*-?\s*\d{3,5}[A-Z]?)',
            r'(iPhone\s*\d+[\s\w]*)',
            r'(Galaxy\s+\w+\s*\d*)',
            r'(Redmi\s*\w+\s*\d*)',
            r'(Mate\s*\d+)',
            r'(P\s*\d+|nova\s*\d+)',
        ]
        
        for pattern in model_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return None

    def _extract_keywords(self, text: str, ocr_results: List[Dict]) -> List[str]:
        stop_words = set([
            '的', '了', '是', '在', '有', '和', '与', '或', '这', '那',
            '我', '你', '他', '她', '它', '们', '为', '以', '于', '上',
            '下', '中', '之', '等', '及', '但', '而', '也', '又', '再',
            '被', '把', '让', '给', '从', '向', '对', '跟', '和', '与',
            '元', '价格', '品牌', '型号', '规格', '尺寸', '重量', '颜色',
            'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been',
            'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
            'could', 'should', 'may', 'might', 'must', 'shall', 'can',
            'for', 'of', 'in', 'on', 'at', 'to', 'from', 'with', 'by',
        ])
        
        words = re.findall(r'[\u4e00-\u9fa5]+|[a-zA-Z0-9]+', text)
        
        keywords = []
        for word in words:
            if len(word) > 1 and word.lower() not in stop_words:
                keywords.append(word)
        
        seen = set()
        unique_keywords = []
        for kw in keywords:
            if kw not in seen:
                seen.add(kw)
                unique_keywords.append(kw)
        
        return unique_keywords

    def generate_search_query(self, product_info: Dict) -> str:
        query_parts = []
        
        if product_info.get('brand'):
            query_parts.append(product_info['brand'])
        
        if product_info.get('model'):
            query_parts.append(product_info['model'])
        
        if product_info.get('product_name'):
            query_parts.append(product_info['product_name'])
        
        if product_info.get('keywords'):
            query_parts.extend(product_info['keywords'][:3])
        
        if not query_parts:
            query_parts = product_info.get('all_text', '').split()[:5]
        
        return ' '.join(query_parts)

    def draw_ocr_results(self, image: np.ndarray, ocr_results: List[Dict]) -> np.ndarray:
        img_copy = image.copy()
        
        for result in ocr_results:
            if result.get('box'):
                box = np.array(result['box'], dtype=np.int32)
                cv2.polylines(img_copy, [box], True, (0, 255, 0), 2)
                
                x, y, w, h = result['bbox']
                text = result['text']
                confidence = result['confidence']
                
                label = f"{text} ({confidence:.2f})"
                cv2.putText(img_copy, label, (x, y - 10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        
        return img_copy
