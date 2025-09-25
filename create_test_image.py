#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
创建测试图像 - 包含多个球体用于测试分割功能
"""

import numpy as np
import cv2
from PIL import Image, ImageDraw
import os

def create_test_sphere_image():
    """创建包含多个球体的测试图像"""
    # 创建白色背景图像
    width, height = 800, 600
    image = Image.new('L', (width, height), 255)  # 白色背景
    draw = ImageDraw.Draw(image)
    
    # 定义球体参数 (x, y, radius, intensity)
    spheres = [
        (150, 150, 40, 50),   # 左上角大球
        (350, 120, 25, 80),   # 中上小球
        (600, 180, 35, 60),   # 右上中球  
        (200, 300, 30, 70),   # 左中球
        (450, 280, 45, 40),   # 中心大球
        (650, 350, 20, 90),   # 右中小球
        (180, 450, 35, 55),   # 左下球
        (400, 480, 28, 75),   # 中下球
        (580, 500, 38, 45),   # 右下球
    ]
    
    # 绘制球体（使用灰度值创建球体效果）
    for x, y, radius, intensity in spheres:
        # 创建渐变球体效果
        for r in range(radius, 0, -2):
            # 计算当前半径对应的灰度值
            gray_value = intensity + (255 - intensity) * (radius - r) / radius
            gray_value = max(0, min(255, int(gray_value)))
            
            # 绘制圆
            bbox = [x - r, y - r, x + r, y + r]
            draw.ellipse(bbox, fill=gray_value)
    
    # 添加一些噪声
    img_array = np.array(image)
    noise = np.random.normal(0, 10, img_array.shape)
    img_array = np.clip(img_array + noise, 0, 255).astype(np.uint8)
    
    # 保存图像
    result_image = Image.fromarray(img_array)
    return result_image

def create_simple_circles():
    """创建简单的圆形图像用于测试"""
    # 创建图像
    img = np.zeros((400, 400), dtype=np.uint8)
    
    # 绘制几个圆
    cv2.circle(img, (100, 100), 30, 200, -1)
    cv2.circle(img, (300, 100), 25, 180, -1)  
    cv2.circle(img, (200, 250), 40, 150, -1)
    cv2.circle(img, (120, 300), 20, 220, -1)
    cv2.circle(img, (320, 320), 35, 160, -1)
    
    return Image.fromarray(img)

if __name__ == "__main__":
    # 确保测试图像目录存在
    test_dir = os.path.join(os.path.dirname(__file__), 'test_images')
    os.makedirs(test_dir, exist_ok=True)
    
    # 创建测试图像
    print("创建球体测试图像...")
    sphere_image = create_test_sphere_image()
    sphere_path = os.path.join(test_dir, 'test_spheres.png')
    sphere_image.save(sphere_path)
    print(f"球体图像已保存: {sphere_path}")
    
    # 创建简单圆形图像  
    print("创建圆形测试图像...")
    circle_image = create_simple_circles()
    circle_path = os.path.join(test_dir, 'test_circles.png')
    circle_image.save(circle_path)
    print(f"圆形图像已保存: {circle_path}")
    
    print("测试图像创建完成！")