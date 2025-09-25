// SFRT优化系统 - 前端JavaScript

class SFRTApp {
    constructor() {
        this.initializeElements();
        this.bindEvents();
        this.updateStatus();
        this.initializeRangeSliders();
    }

    initializeElements() {
        // 获取DOM元素
        this.imageInput = document.getElementById('imageInput');
        this.uploadBtn = document.getElementById('uploadBtn');
        this.processBtn = document.getElementById('processBtn');
        this.exportBtn = document.getElementById('exportBtn');
        
        this.originalImage = document.getElementById('originalImage');
        this.processedImage = document.getElementById('processedImage');
        this.originalImagePlaceholder = document.getElementById('originalImagePlaceholder');
        this.processedImagePlaceholder = document.getElementById('processedImagePlaceholder');
        
        this.progressSection = document.getElementById('progressSection');
        this.progressBar = document.getElementById('progressBar');
        this.progressText = document.getElementById('progressText');
        
        this.resultsPanel = document.getElementById('resultsPanel');
        this.sphereCount = document.getElementById('sphereCount');
        this.sphereDetails = document.getElementById('sphereDetails');
        this.sphereList = document.getElementById('sphereList');
        this.downloadLink = document.getElementById('downloadLink');
        this.downloadDicom = document.getElementById('downloadDicom');
        
        this.statusIndicator = document.getElementById('status-indicator');
        this.notificationToast = document.getElementById('notificationToast');
        this.toastMessage = document.getElementById('toastMessage');
        
        // 参数控件
        this.minRadius = document.getElementById('minRadius');
        this.maxRadius = document.getElementById('maxRadius');
        this.threshold = document.getElementById('threshold');
        this.patientName = document.getElementById('patientName');
        this.studyDescription = document.getElementById('studyDescription');
        
        // 当前状态
        this.currentImageData = null;
        this.currentSpheres = [];
        this.isProcessing = false;
    }

    bindEvents() {
        // 文件上传
        this.uploadBtn.addEventListener('click', () => this.uploadImage());
        this.imageInput.addEventListener('change', () => this.handleFileSelect());
        
        // 图像处理
        this.processBtn.addEventListener('click', () => this.processImage());
        
        // DICOM导出
        this.exportBtn.addEventListener('click', () => this.exportDicom());
        
        // 范围滑块事件
        this.minRadius.addEventListener('input', () => this.updateRangeValue('minRadius'));
        this.maxRadius.addEventListener('input', () => this.updateRangeValue('maxRadius'));
        this.threshold.addEventListener('input', () => this.updateRangeValue('threshold'));
    }

    initializeRangeSliders() {
        // 初始化范围滑块显示值
        this.updateRangeValue('minRadius');
        this.updateRangeValue('maxRadius');
        this.updateRangeValue('threshold');
    }

    updateRangeValue(elementId) {
        const element = document.getElementById(elementId);
        const valueElement = document.getElementById(elementId + 'Value');
        if (element && valueElement) {
            valueElement.textContent = element.value;
        }
    }

    handleFileSelect() {
        const file = this.imageInput.files[0];
        if (file) {
            this.uploadBtn.textContent = `上传 "${file.name}"`;
            this.uploadBtn.classList.remove('btn-primary');
            this.uploadBtn.classList.add('btn-success');
        }
    }

    async uploadImage() {
        if (!this.imageInput.files[0]) {
            this.showNotification('请先选择图像文件', 'warning');
            return;
        }

        const formData = new FormData();
        formData.append('file', this.imageInput.files[0]);

        try {
            this.showProgress('上传图像中...', 20);
            
            const response = await fetch('/api/upload', {
                method: 'POST',
                body: formData
            });

            const result = await response.json();
            
            if (result.success) {
                this.currentImageData = result.image_data;
                this.displayOriginalImage(result.image_data);
                this.processBtn.disabled = false;
                this.showNotification(result.message, 'success');
                
                // 重置处理结果
                this.resetProcessingResults();
            } else {
                this.showNotification(result.error, 'error');
            }
        } catch (error) {
            this.showNotification(`上传失败: ${error.message}`, 'error');
        } finally {
            this.hideProgress();
        }
    }

    async processImage() {
        if (!this.currentImageData) {
            this.showNotification('请先上传图像', 'warning');
            return;
        }

        const params = {
            min_radius: parseInt(this.minRadius.value),
            max_radius: parseInt(this.maxRadius.value),
            threshold: parseFloat(this.threshold.value)
        };

        try {
            this.isProcessing = true;
            this.processBtn.disabled = true;
            this.showProgress('正在分析图像中的球体...', 50);

            const response = await fetch('/api/process', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(params)
            });

            const result = await response.json();

            if (result.success) {
                this.displayProcessedImage(result.processed_image);
                this.currentSpheres = result.spheres;
                this.displayResults(result);
                this.exportBtn.disabled = false;
                this.showNotification(result.message, 'success');
            } else {
                this.showNotification(result.error, 'error');
            }
        } catch (error) {
            this.showNotification(`处理失败: ${error.message}`, 'error');
        } finally {
            this.isProcessing = false;
            this.processBtn.disabled = false;
            this.hideProgress();
        }
    }

    async exportDicom() {
        if (this.currentSpheres.length === 0) {
            this.showNotification('请先处理图像', 'warning');
            return;
        }

        const params = {
            patient_name: this.patientName.value || '测试患者',
            study_description: this.studyDescription.value || '球体分割分析'
        };

        try {
            this.showProgress('正在创建DICOM文件...', 80);

            const response = await fetch('/api/export_dicom', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(params)
            });

            const result = await response.json();

            if (result.success) {
                this.downloadDicom.href = result.download_url;
                this.downloadDicom.download = result.filename;
                this.downloadLink.style.display = 'block';
                this.showNotification(result.message, 'success');
            } else {
                this.showNotification(result.error, 'error');
            }
        } catch (error) {
            this.showNotification(`DICOM导出失败: ${error.message}`, 'error');
        } finally {
            this.hideProgress();
        }
    }

    displayOriginalImage(imageData) {
        this.originalImage.src = imageData;
        this.originalImage.style.display = 'block';
        this.originalImagePlaceholder.style.display = 'none';
    }

    displayProcessedImage(imageData) {
        this.processedImage.src = imageData;
        this.processedImage.style.display = 'block';
        this.processedImagePlaceholder.style.display = 'none';
    }

    displayResults(result) {
        // 显示结果面板
        this.resultsPanel.style.display = 'block';
        this.sphereCount.textContent = result.sphere_count;

        // 显示球体详情
        if (result.spheres && result.spheres.length > 0) {
            this.sphereDetails.style.display = 'block';
            this.displaySphereList(result.spheres);
        }
    }

    displaySphereList(spheres) {
        this.sphereList.innerHTML = '';
        
        spheres.forEach((sphere, index) => {
            const sphereItem = document.createElement('div');
            sphereItem.className = 'sphere-item';
            sphereItem.innerHTML = `
                <div class="sphere-id">球体 #${sphere.id}</div>
                <div class="sphere-info">
                    <div>中心: (${sphere.center[0].toFixed(1)}, ${sphere.center[1].toFixed(1)})</div>
                    <div>半径: ${sphere.radius.toFixed(1)} 像素</div>
                    <div>面积: ${sphere.area.toFixed(0)} 像素²</div>
                </div>
            `;
            
            // 添加点击高亮效果
            sphereItem.addEventListener('mouseenter', () => {
                sphereItem.classList.add('sphere-highlight');
            });
            
            sphereItem.addEventListener('mouseleave', () => {
                sphereItem.classList.remove('sphere-highlight');
            });
            
            this.sphereList.appendChild(sphereItem);
        });
    }

    resetProcessingResults() {
        this.processedImage.style.display = 'none';
        this.processedImagePlaceholder.style.display = 'flex';
        this.resultsPanel.style.display = 'none';
        this.sphereDetails.style.display = 'none';
        this.downloadLink.style.display = 'none';
        this.exportBtn.disabled = true;
        this.currentSpheres = [];
    }

    showProgress(text, percentage) {
        this.progressText.textContent = text;
        this.progressBar.style.width = `${percentage}%`;
        this.progressSection.style.display = 'block';
    }

    hideProgress() {
        setTimeout(() => {
            this.progressSection.style.display = 'none';
        }, 500);
    }

    showNotification(message, type = 'info') {
        const iconMap = {
            'success': 'bi-check-circle-fill text-success',
            'error': 'bi-exclamation-circle-fill text-danger',
            'warning': 'bi-exclamation-triangle-fill text-warning',
            'info': 'bi-info-circle-fill text-primary'
        };

        const icon = iconMap[type] || iconMap['info'];
        
        // 更新图标
        const toastHeader = this.notificationToast.querySelector('.toast-header i');
        toastHeader.className = `bi ${icon} me-2`;
        
        // 更新消息
        this.toastMessage.textContent = message;
        
        // 显示Toast
        const toast = new bootstrap.Toast(this.notificationToast, {
            delay: type === 'error' ? 5000 : 3000
        });
        toast.show();
    }

    async updateStatus() {
        try {
            const response = await fetch('/api/status');
            const status = await response.json();
            
            if (status.status === 'running') {
                this.statusIndicator.innerHTML = '<i class="bi bi-circle-fill text-success"></i> 系统正常';
            } else {
                this.statusIndicator.innerHTML = '<i class="bi bi-circle-fill text-danger"></i> 系统异常';
            }
        } catch (error) {
            this.statusIndicator.innerHTML = '<i class="bi bi-circle-fill text-danger"></i> 连接失败';
        }
    }
}

// 页面加载完成后初始化应用
document.addEventListener('DOMContentLoaded', () => {
    const app = new SFRTApp();
    
    // 定期更新状态
    setInterval(() => {
        app.updateStatus();
    }, 30000); // 每30秒检查一次状态
});

// 全局错误处理
window.addEventListener('error', (event) => {
    console.error('全局错误:', event.error);
});

// 处理未捕获的Promise拒绝
window.addEventListener('unhandledrejection', (event) => {
    console.error('未处理的Promise拒绝:', event.reason);
    event.preventDefault();
});