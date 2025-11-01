# AI图像匹配绘图系统

这是一个基于感知哈希算法的AI图像匹配系统，用户可以在前端绘制图案，系统会自动与参考图像库进行匹配，找出最相似的图像。

## 功能特点

- 🎨 **中心对称绘图**: 支持2-12个对称轴的实时绘图
- 🎯 **AI图像匹配**: 使用感知哈希算法进行图像相似度比较
- 📱 **响应式设计**: 支持桌面和移动设备
- 🚀 **实时匹配**: 绘制完成后立即进行图像匹配
- 📊 **详细结果**: 显示匹配文件名、相似度百分比和汉明距离

## 技术栈

### 前端
- HTML5 Canvas
- JavaScript (ES6+)
- CSS3 (响应式设计)

### 后端
- Python 3.7+
- Flask (Web框架)
- OpenCV (图像处理)
- Pillow (图像操作)
- NumPy (数值计算)

## 环境要求

- Python 3.7 或更高版本
- pip (Python包管理器)
- 现代浏览器 (Chrome, Firefox, Safari, Edge)

## 安装步骤

### 1. 克隆或下载项目
```bash
# 如果使用git
git clone <repository-url>
cd 图案绘制

# 或者直接下载ZIP文件并解压
```

### 2. 安装Python依赖
```bash
# 安装依赖包
pip install -r requirements.txt
```

### 3. 准备参考图像
将您的50张待匹配图片放入 `reference_images/` 目录中。

支持的格式：PNG, JPEG, BMP, GIF

### 4. 启动服务器
```bash
# 启动Flask服务器
python app.py
```

服务器将在 `http://localhost:5000` 启动。

### 5. 打开浏览器
访问 `http://localhost:5000` 开始使用。

## 使用说明

### 绘图功能
1. 在画布上拖动鼠标绘制图案
2. 选择不同的颜色和画笔大小
3. 调整对称轴数（2-12个）
4. 使用"清除画布"重新开始

### AI图像匹配
1. 完成绘图后，点击"AI图像匹配"按钮
2. 系统会自动计算感知哈希值
3. 与参考图像库中的所有图像进行比较
4. 显示最匹配的图像和相似度

### 匹配算法说明
- **感知哈希**: 将图像转换为64位哈希值
- **汉明距离**: 计算两个哈希值之间的差异
- **相似度**: 基于汉明距离计算的百分比相似度

## 项目结构

```
图案绘制/
├── app.py                 # Flask后端服务器
├── requirements.txt       # Python依赖
├── index.html            # 原始前端页面
├── script.js             # 前端JavaScript
├── style.css             # 前端样式
├── templates/
│   └── index.html        # Flask模板页面
├── reference_images/     # 参考图像目录
│   └── README.md         # 图像说明
└── README.md             # 项目说明
```

## API接口

### POST /api/match
图像匹配接口
```json
{
  "image": "data:image/png;base64,..."
}
```

响应：
```json
{
  "success": true,
  "match": {
    "filename": "pattern_001.png",
    "similarity": 85.5,
    "distance": 9
  },
  "message": "找到最匹配的图像: pattern_001.png, 相似度: 85.50%"
}
```

### GET /api/reference-images
获取参考图像列表
```json
{
  "success": true,
  "images": ["pattern_001.png", "pattern_002.jpg"],
  "count": 2
}
```

## 故障排除

### 常见问题

1. **服务器启动失败**
   - 检查Python版本：`python --version`
   - 检查依赖安装：`pip list`
   - 检查端口占用：确保5000端口未被占用

2. **图像匹配失败**
   - 检查参考图像目录是否存在
   - 检查图像格式是否支持
   - 查看控制台错误信息

3. **前端无法连接后端**
   - 确认服务器正在运行
   - 检查浏览器控制台网络请求
   - 确认CORS设置正确

### 调试模式
服务器默认运行在调试模式，会显示详细的错误信息。

## 性能优化

- 图像预处理：自动调整图像大小
- 哈希缓存：参考图像哈希值会被缓存
- 异步处理：前端使用异步请求避免阻塞

## 扩展功能

可以考虑添加的功能：
- 批量图像上传
- 更多匹配算法（SIFT, ORB等）
- 图像相似度排序
- 匹配历史记录
- 用户账户系统

## 许可证

MIT License

## 联系方式

如有问题或建议，请联系开发者。
