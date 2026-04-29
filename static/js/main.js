const App = {
    currentData: null,
    products: [],
    
    init() {
        this.bindEvents();
        this.hideAllSections();
    },
    
    bindEvents() {
        const uploadArea = document.getElementById('upload-area');
        const fileInput = document.getElementById('file-input');
        const uploadBtn = document.getElementById('upload-btn');
        const searchBtn = document.getElementById('search-btn');
        const searchInput = document.getElementById('search-input');
        const textSearchBtn = document.getElementById('text-search-btn');
        const textSearchInput = document.getElementById('text-search-input');
        
        if (uploadArea) {
            uploadArea.addEventListener('click', () => fileInput.click());
            
            uploadArea.addEventListener('dragover', (e) => {
                e.preventDefault();
                uploadArea.classList.add('dragover');
            });
            
            uploadArea.addEventListener('dragleave', () => {
                uploadArea.classList.remove('dragover');
            });
            
            uploadArea.addEventListener('drop', (e) => {
                e.preventDefault();
                uploadArea.classList.remove('dragover');
                const files = e.dataTransfer.files;
                if (files.length > 0) {
                    this.handleFileUpload(files[0]);
                }
            });
        }
        
        if (fileInput) {
            fileInput.addEventListener('change', (e) => {
                if (e.target.files.length > 0) {
                    this.handleFileUpload(e.target.files[0]);
                }
            });
        }
        
        if (uploadBtn) {
            uploadBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                fileInput.click();
            });
        }
        
        if (searchBtn) {
            searchBtn.addEventListener('click', () => {
                const query = searchInput.value.trim();
                if (query) {
                    this.searchProducts(query);
                }
            });
        }
        
        if (searchInput) {
            searchInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter') {
                    const query = searchInput.value.trim();
                    if (query) {
                        this.searchProducts(query);
                    }
                }
            });
        }
        
        if (textSearchBtn) {
            textSearchBtn.addEventListener('click', () => {
                const text = textSearchInput.value.trim();
                if (text) {
                    this.searchByText(text);
                }
            });
        }
        
        if (textSearchInput) {
            textSearchInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter') {
                    const text = textSearchInput.value.trim();
                    if (text) {
                        this.searchByText(text);
                    }
                }
            });
        }
    },
    
    hideAllSections() {
        const sections = [
            'image-info-section',
            'preprocessed-section',
            'ocr-section',
            'product-info-section',
            'search-section',
            'results-section'
        ];
        
        sections.forEach(id => {
            const el = document.getElementById(id);
            if (el) el.classList.add('hidden');
        });
    },
    
    async handleFileUpload(file) {
        const allowedTypes = ['image/png', 'image/jpeg', 'image/jpg', 'image/gif', 'image/bmp'];
        
        if (!allowedTypes.includes(file.type)) {
            this.showError('请上传有效的图片文件（PNG、JPG、GIF、BMP）');
            return;
        }
        
        const maxSize = 16 * 1024 * 1024;
        if (file.size > maxSize) {
            this.showError('文件大小不能超过16MB');
            return;
        }
        
        this.showLoading('upload-loading');
        
        const formData = new FormData();
        formData.append('image', file);
        
        try {
            const response = await fetch('/upload', {
                method: 'POST',
                body: formData
            });
            
            const result = await response.json();
            
            this.hideLoading('upload-loading');
            
            if (result.success) {
                this.currentData = result;
                this.displayUploadResult(result);
            } else {
                this.showError(result.error || '上传失败');
            }
        } catch (error) {
            this.hideLoading('upload-loading');
            this.showError('网络错误，请稍后重试');
            console.error(error);
        }
    },
    
    displayUploadResult(data) {
        this.showSection('image-info-section');
        this.showSection('preprocessed-section');
        this.showSection('ocr-section');
        this.showSection('product-info-section');
        this.showSection('search-section');
        
        if (data.original_image) {
            const originalImg = document.getElementById('original-image');
            if (originalImg) {
                originalImg.src = data.original_image;
            }
        }
        
        if (data.preprocessed_image) {
            const preprocessedImg = document.getElementById('preprocessed-image');
            if (preprocessedImg) {
                preprocessedImg.src = data.preprocessed_image;
            }
        }
        
        if (data.ocr_image) {
            const ocrImg = document.getElementById('ocr-image');
            if (ocrImg) {
                ocrImg.src = data.ocr_image;
            }
        }
        
        this.displayImageInfo(data.image_info);
        this.displayOCRResults(data.ocr_results);
        this.displayProductInfo(data.product_info, data.search_query);
        
        const searchInput = document.getElementById('search-input');
        if (searchInput && data.search_query) {
            searchInput.value = data.search_query;
        }
    },
    
    displayImageInfo(info) {
        if (!info) return;
        
        const infoHtml = `
            <div class="info-grid">
                <div class="info-item">
                    <div class="label">图片宽度</div>
                    <div class="value">${info.width || '-'} px</div>
                </div>
                <div class="info-item">
                    <div class="label">图片高度</div>
                    <div class="value">${info.height || '-'} px</div>
                </div>
                <div class="info-item">
                    <div class="label">模糊度评分</div>
                    <div class="value" style="color: ${info.is_blurry ? '#ff4d4f' : '#52c41a'}">
                        ${(info.blur_score || 0).toFixed(2)}
                    </div>
                </div>
                <div class="info-item">
                    <div class="label">噪点评分</div>
                    <div class="value" style="color: ${info.is_noisy ? '#ff4d4f' : '#52c41a'}">
                        ${(info.noise_score || 0).toFixed(2)}
                    </div>
                </div>
            </div>
        `;
        
        const container = document.getElementById('image-info-container');
        if (container) {
            container.innerHTML = infoHtml;
        }
    },
    
    displayOCRResults(results) {
        if (!results || results.length === 0) {
            const container = document.getElementById('ocr-results-container');
            if (container) {
                container.innerHTML = '<div class="no-results"><div class="icon">📝</div><p>未识别到文字</p></div>';
            }
            return;
        }
        
        const sortedResults = [...results].sort((a, b) => b.confidence - a.confidence);
        
        const resultsHtml = sortedResults.map(result => `
            <div class="ocr-item">
                <span class="ocr-text">${this.escapeHtml(result.text)}</span>
                <span class="ocr-confidence">${(result.confidence * 100).toFixed(1)}%</span>
            </div>
        `).join('');
        
        const container = document.getElementById('ocr-results-container');
        if (container) {
            container.innerHTML = resultsHtml;
        }
    },
    
    displayProductInfo(info, searchQuery) {
        if (!info) return;
        
        const infoHtml = `
            <div class="product-info-card">
                <div class="product-info-header">
                    <div class="product-info-title">提取的商品信息</div>
                    <div class="product-info-actions">
                        <button class="btn-action" onclick="App.searchWithQuery()">使用此关键词搜索</button>
                    </div>
                </div>
                <div class="info-grid">
                    ${info.brand ? `
                    <div class="info-item">
                        <div class="label">品牌</div>
                        <div class="value">${this.escapeHtml(info.brand)}</div>
                    </div>
                    ` : ''}
                    ${info.model ? `
                    <div class="info-item">
                        <div class="label">型号</div>
                        <div class="value">${this.escapeHtml(info.model)}</div>
                    </div>
                    ` : ''}
                    ${info.product_name ? `
                    <div class="info-item">
                        <div class="label">商品名称</div>
                        <div class="value">${this.escapeHtml(info.product_name)}</div>
                    </div>
                    ` : ''}
                    ${info.price ? `
                    <div class="info-item">
                        <div class="label">参考价格</div>
                        <div class="value" style="color: #ff4d4f">¥${this.escapeHtml(info.price)}</div>
                    </div>
                    ` : ''}
                    ${info.color ? `
                    <div class="info-item">
                        <div class="label">颜色</div>
                        <div class="value">${this.escapeHtml(info.color)}</div>
                    </div>
                    ` : ''}
                    ${info.size ? `
                    <div class="info-item">
                        <div class="label">尺寸</div>
                        <div class="value">${this.escapeHtml(info.size)}</div>
                    </div>
                    ` : ''}
                </div>
                ${info.specs && Object.keys(info.specs).length > 0 ? `
                <div style="margin-top: 16px;">
                    <div style="font-weight: 500; margin-bottom: 8px; color: #666;">规格参数</div>
                    <div class="info-grid">
                        ${Object.entries(info.specs).map(([key, value]) => `
                        <div class="info-item">
                            <div class="label">${this.formatSpecKey(key)}</div>
                            <div class="value">${this.escapeHtml(value)}</div>
                        </div>
                        `).join('')}
                    </div>
                </div>
                ` : ''}
                ${info.keywords && info.keywords.length > 0 ? `
                <div style="margin-top: 16px;">
                    <div style="font-weight: 500; margin-bottom: 8px; color: #666;">关键词</div>
                    <div class="keywords-container">
                        ${info.keywords.map(kw => `
                        <span class="keyword-tag" onclick="App.searchWithKeyword('${this.escapeHtml(kw)}')">${this.escapeHtml(kw)}</span>
                        `).join('')}
                    </div>
                </div>
                ` : ''}
            </div>
        `;
        
        const container = document.getElementById('product-info-container');
        if (container) {
            container.innerHTML = infoHtml;
        }
    },
    
    formatSpecKey(key) {
        const keyMap = {
            'memory': '内存',
            'storage': '存储',
            'screen_size': '屏幕尺寸',
            'resolution': '分辨率',
            'battery': '电池容量',
            'weight': '重量',
            'processor': '处理器'
        };
        return keyMap[key] || key;
    },
    
    searchWithQuery() {
        const searchInput = document.getElementById('search-input');
        if (searchInput && searchInput.value.trim()) {
            this.searchProducts(searchInput.value.trim());
        }
    },
    
    searchWithKeyword(keyword) {
        const searchInput = document.getElementById('search-input');
        if (searchInput) {
            searchInput.value = keyword;
        }
        this.searchProducts(keyword);
    },
    
    async searchProducts(query, maxResults = 5) {
        this.showLoading('search-loading');
        this.hideSection('results-section');
        
        try {
            const response = await fetch('/search', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    query: query,
                    max_results: maxResults
                })
            });
            
            const result = await response.json();
            
            this.hideLoading('search-loading');
            
            if (result.success) {
                this.products = result.products || [];
                this.displaySearchResults(result);
            } else {
                this.showError(result.error || '搜索失败');
            }
        } catch (error) {
            this.hideLoading('search-loading');
            this.showError('网络错误，请稍后重试');
            console.error(error);
        }
    },
    
    async searchByText(text, maxResults = 5) {
        this.showLoading('search-loading');
        this.hideSection('results-section');
        
        try {
            const response = await fetch('/search-by-text', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    text: text,
                    max_results: maxResults
                })
            });
            
            const result = await response.json();
            
            this.hideLoading('search-loading');
            
            if (result.success) {
                this.products = result.products || [];
                this.displaySearchResults(result);
            } else {
                this.showError(result.error || '搜索失败');
            }
        } catch (error) {
            this.hideLoading('search-loading');
            this.showError('网络错误，请稍后重试');
            console.error(error);
        }
    },
    
    displaySearchResults(result) {
        this.showSection('results-section');
        
        const stats = result.stats || {};
        const products = result.products || [];
        const platformStats = result.platform_stats || {};
        
        const statsHtml = `
            <div class="stats-container">
                <div class="stat-card">
                    <div class="label">商品总数</div>
                    <div class="value">${stats.count || 0}</div>
                </div>
                <div class="stat-card">
                    <div class="label">最低价</div>
                    <div class="value">¥${(stats.min_price || 0).toFixed(2)}</div>
                </div>
                <div class="stat-card">
                    <div class="label">最高价</div>
                    <div class="value">¥${(stats.max_price || 0).toFixed(2)}</div>
                </div>
                <div class="stat-card">
                    <div class="label">平均价</div>
                    <div class="value">¥${(stats.avg_price || 0).toFixed(2)}</div>
                </div>
            </div>
        `;
        
        const statsContainer = document.getElementById('stats-container');
        if (statsContainer) {
            statsContainer.innerHTML = statsHtml;
        }
        
        if (Object.keys(platformStats).length > 0) {
            const platformStatsHtml = `
                <div class="platform-stats">
                    ${Object.entries(platformStats).map(([platform, data]) => `
                        <div class="platform-stat-card">
                            <div class="platform-name">
                                <span class="platform-dot" style="background-color: ${this.getPlatformColor(platform)}"></span>
                                ${data.name || platform}
                            </div>
                            <div class="platform-price">¥${(data.stats?.min_price || 0).toFixed(2)}</div>
                            <div class="platform-count">共 ${data.count} 件商品</div>
                        </div>
                    `).join('')}
                </div>
            `;
            
            const platformStatsContainer = document.getElementById('platform-stats-container');
            if (platformStatsContainer) {
                platformStatsContainer.innerHTML = platformStatsHtml;
            }
        }
        
        if (products.length === 0) {
            const productsContainer = document.getElementById('products-container');
            if (productsContainer) {
                productsContainer.innerHTML = `
                    <div class="no-results">
                        <div class="icon">🔍</div>
                        <p>未找到相关商品</p>
                    </div>
                `;
            }
            return;
        }
        
        const productsHtml = products.map((product, index) => `
            <div class="product-card fade-in" style="animation-delay: ${index * 0.05}s">
                <div class="product-image-container">
                    <span class="product-badge" style="background-color: ${product.platform_color}">
                        ${product.platform_name}
                    </span>
                    <span class="product-rank">${index + 1}</span>
                    <img class="product-image" src="${product.image_url || 'data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 width=%22200%22 height=%22200%22 viewBox=%220 0 200 200%22%3E%3Crect fill=%22%23f5f5f5%22 width=%22200%22 height=%22200%22/%3E%3Ctext fill=%22%23999%22 font-family=%22sans-serif%22 font-size=%2214%22 x=%2250%22 y=%22108%22%3E暂无图片%3C/text%3E%3C/svg%3E'}" 
                         alt="${this.escapeHtml(product.title)}"
                         onerror="this.src='data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 width=%22200%22 height=%22200%22 viewBox=%220 0 200 200%22%3E%3Crect fill=%22%23f5f5f5%22 width=%22200%22 height=%22200%22/%3E%3Ctext fill=%22%23999%22 font-family=%22sans-serif%22 font-size=%2214%22 x=%2250%22 y=%22108%22%3E暂无图片%3C/text%3E%3C/svg%3E'">
                </div>
                <div class="product-content">
                    <h3 class="product-title" title="${this.escapeHtml(product.title)}">
                        ${this.escapeHtml(product.title)}
                    </h3>
                    <div class="product-price-row">
                        <span class="product-price">${product.price_str || `¥${product.price.toFixed(2)}`}</span>
                    </div>
                    <div class="product-meta">
                        <span class="product-sales">
                            <span>📊</span>
                            ${product.sales || '-'}
                        </span>
                        <span class="product-shop" title="${this.escapeHtml(product.shop_name || '')}">
                            ${this.escapeHtml(product.shop_name || '')}
                        </span>
                    </div>
                    ${product.location ? `<div class="product-location">📍 ${this.escapeHtml(product.location)}</div>` : ''}
                    ${product.similarity !== undefined ? `
                    <div class="product-similarity">
                        <div class="similarity-bar">
                            <div class="similarity-fill" style="width: ${product.similarity * 100}%"></div>
                        </div>
                        <div class="similarity-label">
                            <span>匹配度</span>
                            <span>${(product.similarity * 100).toFixed(1)}%</span>
                        </div>
                    </div>
                    ` : ''}
                    ${product.is_mock ? '<div class="mock-note">⚠️ 示例数据（真实数据需要配置API或爬虫）</div>' : ''}
                    <div class="product-actions">
                        <a href="${product.detail_url}" target="_blank" class="btn-buy">
                            🛒 前往购买
                        </a>
                        <button class="btn-compare" title="加入对比">
                            ⚖️
                        </button>
                    </div>
                </div>
            </div>
        `).join('');
        
        const productsContainer = document.getElementById('products-container');
        if (productsContainer) {
            productsContainer.innerHTML = productsHtml;
        }
        
        const queryDisplay = document.getElementById('query-display');
        if (queryDisplay) {
            queryDisplay.textContent = `"${result.query || result.search_text || ''}"`;
        }
    },
    
    getPlatformColor(platform) {
        const colors = {
            'taobao': '#FF5000',
            'tmall': '#FF0036',
            'jd': '#E4393C',
            'pdd': '#E02E24'
        };
        return colors[platform] || '#666';
    },
    
    showLoading(loadingId) {
        const loading = document.getElementById(loadingId);
        if (loading) {
            loading.classList.add('active');
        }
    },
    
    hideLoading(loadingId) {
        const loading = document.getElementById(loadingId);
        if (loading) {
            loading.classList.remove('active');
        }
    },
    
    showSection(sectionId) {
        const section = document.getElementById(sectionId);
        if (section) {
            section.classList.remove('hidden');
        }
    },
    
    hideSection(sectionId) {
        const section = document.getElementById(sectionId);
        if (section) {
            section.classList.add('hidden');
        }
    },
    
    showError(message) {
        const errorHtml = `
            <div class="error-message" style="margin: 20px;">
                <div class="error-title">❌ 错误</div>
                <div class="error-detail">${this.escapeHtml(message)}</div>
            </div>
        `;
        
        const mainContainer = document.querySelector('.container');
        if (mainContainer) {
            const existingError = mainContainer.querySelector('.error-message');
            if (existingError) {
                existingError.remove();
            }
            mainContainer.insertAdjacentHTML('afterbegin', errorHtml);
            
            setTimeout(() => {
                const errorEl = mainContainer.querySelector('.error-message');
                if (errorEl) {
                    errorEl.remove();
                }
            }, 5000);
        }
    },
    
    escapeHtml(text) {
        if (!text) return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
};

document.addEventListener('DOMContentLoaded', () => {
    App.init();
});
