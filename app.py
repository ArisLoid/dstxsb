import os
import uuid
import time
from flask import Flask, render_template, request, jsonify, url_for
from werkzeug.utils import secure_filename
import numpy as np
import cv2

import config
from modules.image_preprocess import ImagePreprocessor
from modules.ocr_extractor import OCRExtractor
from modules.nearest_neighbor import NearestNeighborSearch, TextSimilarityCalculator
from modules.ecommerce_scraper import EcommerceScraper


app = Flask(__name__)
app.config.from_object(config)

os.makedirs(config.UPLOAD_FOLDER, exist_ok=True)
os.makedirs(config.OUTPUT_FOLDER, exist_ok=True)


image_preprocessor = ImagePreprocessor(config.IMAGE_PREPROCESS)
ocr_extractor = OCRExtractor(lang=config.OCR_LANG, use_gpu=config.OCR_USE_GPU)
nn_search = NearestNeighborSearch(
    dimension=config.ANNOY_INDEX_SIZE,
    trees=config.ANNOY_TREES
)
ecommerce_scraper = EcommerceScraper(config.ECOMMERCE_PLATFORMS)


def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in config.ALLOWED_EXTENSIONS


def save_uploaded_file(file):
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        unique_filename = f"{uuid.uuid4()}_{filename}"
        file_path = os.path.join(config.UPLOAD_FOLDER, unique_filename)
        file.save(file_path)
        return file_path, unique_filename
    return None, None


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload_image():
    if 'image' not in request.files:
        return jsonify({'error': '没有上传文件'}), 400
    
    file = request.files['image']
    
    if file.filename == '':
        return jsonify({'error': '没有选择文件'}), 400
    
    file_path, filename = save_uploaded_file(file)
    
    if not file_path:
        return jsonify({'error': '文件类型不允许'}), 400
    
    try:
        preprocessed_img = image_preprocessor.preprocess(file_path)
        
        preprocessed_filename = f"preprocessed_{filename}"
        preprocessed_path = os.path.join(config.OUTPUT_FOLDER, preprocessed_filename)
        cv2.imwrite(preprocessed_path, preprocessed_img)
        
        image_info = image_preprocessor.get_image_info(preprocessed_img)
        
        ocr_results = ocr_extractor.extract_text(preprocessed_img)
        
        ocr_img = ocr_extractor.draw_ocr_results(preprocessed_img, ocr_results)
        ocr_filename = f"ocr_{filename}"
        ocr_path = os.path.join(config.OUTPUT_FOLDER, ocr_filename)
        cv2.imwrite(ocr_path, ocr_img)
        
        product_info = ocr_extractor.extract_product_info(ocr_results)
        
        search_query = ocr_extractor.generate_search_query(product_info)
        
        response_data = {
            'success': True,
            'original_image': url_for('static', filename=f'uploads/{filename}'),
            'preprocessed_image': url_for('static', filename=f'outputs/{preprocessed_filename}'),
            'ocr_image': url_for('static', filename=f'outputs/{ocr_filename}'),
            'image_info': image_info,
            'ocr_results': ocr_results,
            'product_info': product_info,
            'search_query': search_query
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        return jsonify({'error': f'处理图像时出错: {str(e)}'}), 500


@app.route('/search', methods=['POST'])
def search_products():
    data = request.get_json()
    
    if not data or 'query' not in data:
        return jsonify({'error': '缺少搜索关键词'}), 400
    
    query = data.get('query', '')
    max_results = data.get('max_results', 5)
    
    if not query.strip():
        return jsonify({'error': '搜索关键词不能为空'}), 400
    
    try:
        search_result = ecommerce_scraper.search_and_compare(query, max_results)
        
        products = search_result.get('products', [])
        
        for product in products:
            product['price_str'] = f"¥{product['price']:.2f}"
            if product.get('is_mock'):
                product['note'] = '示例数据（真实数据需要配置API或爬虫）'
        
        response_data = {
            'success': True,
            'query': query,
            'total_products': len(products),
            'products': products,
            'stats': search_result.get('stats', {}),
            'platform_stats': search_result.get('platform_stats', {}),
            'sorted_by': 'price_ascending'
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        return jsonify({'error': f'搜索商品时出错: {str(e)}'}), 500


@app.route('/search-by-text', methods=['POST'])
def search_by_text():
    data = request.get_json()
    
    if not data or 'text' not in data:
        return jsonify({'error': '缺少搜索文本'}), 400
    
    search_text = data.get('text', '')
    max_results = data.get('max_results', 5)
    
    if not search_text.strip():
        return jsonify({'error': '搜索文本不能为空'}), 400
    
    try:
        mock_product_info = {
            'product_name': search_text,
            'keywords': search_text.split()[:5],
            'all_text': search_text
        }
        
        search_result = ecommerce_scraper.search_and_compare(search_text, max_results)
        
        products = search_result.get('products', [])
        
        if products:
            for product in products:
                product_info = {
                    'product_name': product.get('title', ''),
                    'price': product.get('price', 0),
                    'platform': product.get('platform', ''),
                    'shop_name': product.get('shop_name', ''),
                    'all_text': product.get('title', '')
                }
                similarity = nn_search.calculate_similarity(mock_product_info, product_info)
                product['similarity'] = round(similarity, 4)
                product['price_str'] = f"¥{product['price']:.2f}"
                if product.get('is_mock'):
                    product['note'] = '示例数据'
        
        products.sort(key=lambda x: x.get('price', 0))
        
        response_data = {
            'success': True,
            'search_text': search_text,
            'total_products': len(products),
            'products': products,
            'stats': search_result.get('stats', {}),
            'platform_stats': search_result.get('platform_stats', {})
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        return jsonify({'error': f'搜索时出错: {str(e)}'}), 500


@app.route('/calculate-similarity', methods=['POST'])
def calculate_similarity():
    data = request.get_json()
    
    if not data or 'text1' not in data or 'text2' not in data:
        return jsonify({'error': '缺少必要参数'}), 400
    
    text1 = data.get('text1', '')
    text2 = data.get('text2', '')
    
    try:
        jaccard = TextSimilarityCalculator.jaccard_similarity(text1, text2)
        levenshtein = TextSimilarityCalculator.levenshtein_similarity(text1, text2)
        combined = TextSimilarityCalculator.combined_similarity(text1, text2)
        
        response_data = {
            'success': True,
            'text1': text1,
            'text2': text2,
            'similarity': {
                'jaccard': round(jaccard, 4),
                'levenshtein': round(levenshtein, 4),
                'combined': round(combined, 4)
            }
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        return jsonify({'error': f'计算相似度时出错: {str(e)}'}), 500


@app.route('/process-image', methods=['POST'])
def process_image():
    if 'image' not in request.files:
        return jsonify({'error': '没有上传文件'}), 400
    
    file = request.files['image']
    
    if file.filename == '':
        return jsonify({'error': '没有选择文件'}), 400
    
    file_path, filename = save_uploaded_file(file)
    
    if not file_path:
        return jsonify({'error': '文件类型不允许'}), 400
    
    try:
        preprocessed_img = image_preprocessor.preprocess(file_path)
        
        preprocessed_filename = f"preprocessed_{filename}"
        preprocessed_path = os.path.join(config.OUTPUT_FOLDER, preprocessed_filename)
        cv2.imwrite(preprocessed_path, preprocessed_img)
        
        image_info = image_preprocessor.get_image_info(preprocessed_img)
        
        ocr_results = ocr_extractor.extract_text(preprocessed_img)
        
        product_info = ocr_extractor.extract_product_info(ocr_results)
        
        search_query = ocr_extractor.generate_search_query(product_info)
        
        search_result = ecommerce_scraper.search_and_compare(search_query, 5)
        
        products = search_result.get('products', [])
        
        for product in products:
            product['price_str'] = f"¥{product['price']:.2f}"
        
        response_data = {
            'success': True,
            'step': 'complete',
            'original_image': url_for('static', filename=f'uploads/{filename}'),
            'preprocessed_image': url_for('static', filename=f'outputs/{preprocessed_filename}'),
            'image_info': image_info,
            'ocr_results': ocr_results,
            'product_info': product_info,
            'search_query': search_query,
            'total_products': len(products),
            'products': products,
            'stats': search_result.get('stats', {}),
            'platform_stats': search_result.get('platform_stats', {})
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        return jsonify({'error': f'处理图像时出错: {str(e)}'}), 500


@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': time.time(),
        'version': '1.0.0'
    })


@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': '接口不存在'}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': '服务器内部错误'}), 500


if __name__ == '__main__':
    print("=" * 50)
    print("智能电商比价系统")
    print("Smart E-Commerce Price Comparison System")
    print("=" * 50)
    print("\n功能模块:")
    print("- 图像预处理: ✓")
    print("- OCR文字识别: ✓")
    print("- 商品信息提取: ✓")
    print("- 近似最近邻检索: ✓")
    print("- 电商平台搜索: ✓")
    print("- 价格比较排序: ✓")
    print("\n支持平台: 淘宝、天猫、京东、拼多多")
    print("=" * 50)
    print("\n请在浏览器中访问: http://localhost:5000")
    print("\n" + "=" * 50)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
