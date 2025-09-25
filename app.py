#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SFRT优化 - Web应用
图像生成空间分割的小球处理与DICOM格式输出
"""

from flask import Flask, request, jsonify, send_file, render_template
from flask_cors import CORS
import cv2
import numpy as np
from PIL import Image
import pydicom
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid
import io
import base64
import os
import tempfile
from datetime import datetime
from skimage import measure, morphology
from skimage.segmentation import watershed
from skimage.feature import peak_local_max
from scipy import ndimage as ndi
import json

app = Flask(__name__)
CORS(app)

# 确保上传目录存在
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
OUTPUT_FOLDER = os.path.join(os.path.dirname(__file__), 'output')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

class ImageProcessor:
    """图像处理类，用于生成空间分割的小球"""
    
    def __init__(self):
        self.current_image = None
        self.processed_image = None
        self.spheres = []
    
    def load_image(self, image_data):
        """加载图像数据"""
        try:
            # 如果是base64编码的图像
            if isinstance(image_data, str) and 'data:' in image_data:
                image_bytes = base64.b64decode(image_data.split(',')[1])
                image = Image.open(io.BytesIO(image_bytes))
            elif isinstance(image_data, str):
                # 文件路径
                image = Image.open(image_data)
            else:
                # 文件对象
                image = Image.open(image_data)
            
            # 转换为灰度图像
            if image.mode != 'L':
                image = image.convert('L')
            
            self.current_image = np.array(image)
            return True
        except Exception as e:
            print(f"加载图像失败: {e}")
            return False
    
    def segment_spheres(self, min_radius=5, max_radius=50, threshold=0.6):
        """使用图像处理技术分割小球"""
        if self.current_image is None:
            return False
        
        try:
            # 预处理
            img = self.current_image.copy()
            
            # 高斯滤波去噪
            img_blur = cv2.GaussianBlur(img, (5, 5), 0)
            
            # 阈值分割
            _, binary = cv2.threshold(img_blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # 形态学操作
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
            binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
            binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
            
            # 距离变换
            dist_transform = cv2.distanceTransform(binary, cv2.DIST_L2, 5)
            
            # 寻找局部最大值作为种子点
            local_maxima = peak_local_max(dist_transform, min_distance=min_radius*2, 
                                           threshold_abs=threshold*np.max(dist_transform))
            
            # 创建标记图像
            markers = np.zeros_like(dist_transform, dtype=np.int32)
            for i, (y, x) in enumerate(local_maxima):
                markers[y, x] = i + 1
            
            # 分水岭算法
            labels = watershed(-dist_transform, markers, mask=binary)
            
            # 提取球体信息
            self.spheres = []
            for label_id in np.unique(labels):
                if label_id == 0:  # 背景
                    continue
                
                mask = (labels == label_id)
                props = measure.regionprops(mask.astype(int))[0]
                
                # 计算等效半径
                area = props.area
                radius = np.sqrt(area / np.pi)
                
                if min_radius <= radius <= max_radius:
                    centroid = props.centroid
                    bbox = props.bbox
                    
                    sphere_info = {
                        'id': int(label_id),
                        'center': [float(centroid[1]), float(centroid[0])],  # x, y
                        'radius': float(radius),
                        'area': float(area),
                        'bbox': [int(bbox[1]), int(bbox[0]), int(bbox[3]), int(bbox[2])]  # x1, y1, x2, y2
                    }
                    self.spheres.append(sphere_info)
            
            # 创建结果图像
            result = cv2.cvtColor(self.current_image, cv2.COLOR_GRAY2RGB)
            
            # 绘制检测到的球体
            for sphere in self.spheres:
                center = (int(sphere['center'][0]), int(sphere['center'][1]))
                radius = int(sphere['radius'])
                
                # 绘制圆形边界
                cv2.circle(result, center, radius, (255, 0, 0), 2)
                # 绘制中心点
                cv2.circle(result, center, 2, (0, 255, 0), -1)
                # 添加标签
                cv2.putText(result, f"ID:{sphere['id']}", 
                           (center[0] - 20, center[1] - radius - 5),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
            
            self.processed_image = result
            return True
            
        except Exception as e:
            print(f"球体分割失败: {e}")
            return False
    
    def create_dicom(self, patient_name="测试患者", study_description="球体分割分析"):
        """创建DICOM文件"""
        if self.processed_image is None:
            return None
        
        try:
            # 创建DICOM数据集
            ds = Dataset()
            
            # 文件元信息
            file_meta = FileMetaDataset()
            file_meta.MediaStorageSOPClassUID = "1.2.840.10008.5.1.4.1.1.7"  # Secondary Capture Image Storage
            file_meta.MediaStorageSOPInstanceUID = generate_uid()
            file_meta.ImplementationClassUID = generate_uid()
            file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
            ds.file_meta = file_meta
            
            # 患者信息
            ds.PatientName = patient_name
            ds.PatientID = f"SFRT_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            ds.PatientBirthDate = ""
            ds.PatientSex = ""
            
            # 研究信息
            ds.StudyInstanceUID = generate_uid()
            ds.StudyDate = datetime.now().strftime('%Y%m%d')
            ds.StudyTime = datetime.now().strftime('%H%M%S')
            ds.StudyDescription = study_description
            ds.StudyID = "1"
            
            # 系列信息
            ds.SeriesInstanceUID = generate_uid()
            ds.SeriesNumber = "1"
            ds.SeriesDescription = "球体分割结果"
            ds.Modality = "OT"  # Other
            
            # 图像信息
            ds.SOPInstanceUID = generate_uid()
            ds.SOPClassUID = "1.2.840.10008.5.1.4.1.1.7"
            ds.InstanceNumber = "1"
            
            # 图像参数
            height, width = self.processed_image.shape[:2]
            if len(self.processed_image.shape) == 3:
                # RGB图像
                ds.SamplesPerPixel = 3
                ds.PhotometricInterpretation = "RGB"
                ds.PlanarConfiguration = 0
                pixel_array = self.processed_image
            else:
                # 灰度图像
                ds.SamplesPerPixel = 1
                ds.PhotometricInterpretation = "MONOCHROME2"
                pixel_array = self.processed_image
            
            ds.Rows = height
            ds.Columns = width
            ds.BitsAllocated = 8
            ds.BitsStored = 8
            ds.HighBit = 7
            ds.PixelRepresentation = 0
            
            # 添加像素数据
            ds.PixelData = pixel_array.tobytes()
            
            # 添加球体分析结果作为私有标签
            sphere_json = json.dumps(self.spheres, ensure_ascii=False)
            ds.add_new([0x0009, 0x0010], 'LO', 'SFRT_SPHERES')
            ds.add_new([0x0009, 0x1001], 'LT', sphere_json)
            
            return ds
            
        except Exception as e:
            print(f"创建DICOM失败: {e}")
            return None

# 全局处理器实例
processor = ImageProcessor()

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')

@app.route('/api/upload', methods=['POST'])
def upload_image():
    """上传图像接口"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': '没有上传文件'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': '没有选择文件'}), 400
        
        # 保存上传的文件
        filename = f"upload_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}"
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)
        
        # 加载图像
        if processor.load_image(filepath):
            # 将图像转换为base64用于前端显示
            image_pil = Image.fromarray(processor.current_image)
            buffered = io.BytesIO()
            image_pil.save(buffered, format="PNG")
            img_str = base64.b64encode(buffered.getvalue()).decode()
            
            return jsonify({
                'success': True,
                'message': '图像上传成功',
                'image_data': f"data:image/png;base64,{img_str}",
                'image_shape': processor.current_image.shape
            })
        else:
            return jsonify({'error': '图像加载失败'}), 400
    
    except Exception as e:
        return jsonify({'error': f'上传失败: {str(e)}'}), 500

@app.route('/api/process', methods=['POST'])
def process_image():
    """处理图像分割小球"""
    try:
        data = request.get_json()
        min_radius = data.get('min_radius', 5)
        max_radius = data.get('max_radius', 50)
        threshold = data.get('threshold', 0.6)
        
        if processor.current_image is None:
            return jsonify({'error': '请先上传图像'}), 400
        
        # 执行球体分割
        if processor.segment_spheres(min_radius, max_radius, threshold):
            # 将处理结果转换为base64
            result_pil = Image.fromarray(processor.processed_image)
            buffered = io.BytesIO()
            result_pil.save(buffered, format="PNG")
            img_str = base64.b64encode(buffered.getvalue()).decode()
            
            return jsonify({
                'success': True,
                'message': f'检测到 {len(processor.spheres)} 个球体',
                'processed_image': f"data:image/png;base64,{img_str}",
                'spheres': processor.spheres,
                'sphere_count': len(processor.spheres)
            })
        else:
            return jsonify({'error': '图像处理失败'}), 500
    
    except Exception as e:
        return jsonify({'error': f'处理失败: {str(e)}'}), 500

@app.route('/api/export_dicom', methods=['POST'])
def export_dicom():
    """导出DICOM文件"""
    try:
        data = request.get_json()
        patient_name = data.get('patient_name', '测试患者')
        study_description = data.get('study_description', '球体分割分析')
        
        if processor.processed_image is None:
            return jsonify({'error': '请先处理图像'}), 400
        
        # 创建DICOM文件
        dicom_ds = processor.create_dicom(patient_name, study_description)
        if dicom_ds is None:
            return jsonify({'error': 'DICOM创建失败'}), 500
        
        # 保存DICOM文件
        filename = f"sphere_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.dcm"
        filepath = os.path.join(OUTPUT_FOLDER, filename)
        dicom_ds.save_as(filepath)
        
        return jsonify({
            'success': True,
            'message': 'DICOM文件创建成功',
            'filename': filename,
            'download_url': f'/api/download/{filename}'
        })
    
    except Exception as e:
        return jsonify({'error': f'DICOM导出失败: {str(e)}'}), 500

@app.route('/api/download/<filename>')
def download_file(filename):
    """下载文件"""
    try:
        filepath = os.path.join(OUTPUT_FOLDER, filename)
        if os.path.exists(filepath):
            return send_file(filepath, as_attachment=True)
        else:
            return jsonify({'error': '文件不存在'}), 404
    except Exception as e:
        return jsonify({'error': f'下载失败: {str(e)}'}), 500

@app.route('/api/status')
def get_status():
    """获取系统状态"""
    return jsonify({
        'status': 'running',
        'message': 'SFRT优化系统运行正常',
        'image_loaded': processor.current_image is not None,
        'processed': processor.processed_image is not None,
        'sphere_count': len(processor.spheres)
    })

if __name__ == '__main__':
    print("启动SFRT优化Web服务...")
    print("访问 http://localhost:5000 查看应用")
    app.run(host='0.0.0.0', port=5000, debug=True)