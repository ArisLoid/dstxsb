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
            'results-section',
            'quick-search-section'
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
        this.hideSection('results-section');
        this.hideSection('quick-search-section');
        
        const formData = new FormData();
        formData.append('image', file);
        
        try {
            const response = await fetch('/process-image', {
                method: 'POST',
                body: formData
            });
            
            const result = await response.json();
            
            this.hideLoading('upload-loading');
            
            if (result.success) {
                this.currentData = result;
                this.products = result.products || [];
                this.displaySearchResults(result);
            } else {
                this.showError(result.error || '处理失败');
            }
        } catch (error) {
            this.hideLoading('upload-loading');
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
        this.showSection('quick-search-section');
        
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
            const query = result.query || result.search_query || result.search_text || '';
            queryDisplay.textContent = query ? `"${query}"` : '';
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
