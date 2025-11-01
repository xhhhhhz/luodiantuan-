document.addEventListener('DOMContentLoaded', function() {
    // 获取Canvas元素和上下文
    const canvas = document.getElementById('drawing-canvas');
    const ctx = canvas.getContext('2d');
    
    // 设置Canvas尺寸
    function resizeCanvas() {
        canvas.width = canvas.offsetWidth;
        canvas.height = canvas.offsetHeight;
        drawCenterLines();
    }
    
    // 初始化变量
    let isDrawing = false;
    let lastX = 0;
    let lastY = 0;
    let hue = 0;
    let direction = true;
    let currentColor = '#FF5252';
    let brushSize = 5;
    let symmetry = 4;
    
    // 绘制中心参考线
    function drawCenterLines() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.strokeStyle = 'rgba(255, 255, 255, 0.2)';
        ctx.lineWidth = 1;
        
        // 绘制中心十字线
        ctx.beginPath();
        ctx.moveTo(canvas.width / 2, 0);
        ctx.lineTo(canvas.width / 2, canvas.height);
        ctx.moveTo(0, canvas.height / 2);
        ctx.lineTo(canvas.width, canvas.height / 2);
        ctx.stroke();
    }
    
    // 绘制对称点
    function drawSymmetricalPoints(x, y, size, color) {
        const centerX = canvas.width / 2;
        const centerY = canvas.height / 2;
        const angle = (2 * Math.PI) / symmetry;
        
        for (let i = 0; i < symmetry; i++) {
            const rotatedAngle = angle * i;
            const dx = x - centerX;
            const dy = y - centerY;
            
            // 计算旋转后的坐标
            const newX = centerX + dx * Math.cos(rotatedAngle) - dy * Math.sin(rotatedAngle);
            const newY = centerY + dx * Math.sin(rotatedAngle) + dy * Math.cos(rotatedAngle);
            
            // 绘制点
            ctx.beginPath();
            ctx.arc(newX, newY, size, 0, Math.PI * 2);
            ctx.fillStyle = color;
            ctx.fill();
        }
    }
    
    // 绘制对称线条
    function drawSymmetricalLine(fromX, fromY, toX, toY, size, color) {
        const centerX = canvas.width / 2;
        const centerY = canvas.height / 2;
        const angle = (2 * Math.PI) / symmetry;
        
        for (let i = 0; i < symmetry; i++) {
            const rotatedAngle = angle * i;
            
            // 转换起始点坐标
            const fromDx = fromX - centerX;
            const fromDy = fromY - centerY;
            const newFromX = centerX + fromDx * Math.cos(rotatedAngle) - fromDy * Math.sin(rotatedAngle);
            const newFromY = centerY + fromDx * Math.sin(rotatedAngle) + fromDy * Math.cos(rotatedAngle);
            
            // 转换结束点坐标
            const toDx = toX - centerX;
            const toDy = toY - centerY;
            const newToX = centerX + toDx * Math.cos(rotatedAngle) - toDy * Math.sin(rotatedAngle);
            const newToY = centerY + toDx * Math.sin(rotatedAngle) + toDy * Math.cos(rotatedAngle);
            
            // 绘制线条
            ctx.beginPath();
            ctx.moveTo(newFromX, newFromY);
            ctx.lineTo(newToX, newToY);
            ctx.strokeStyle = color;
            ctx.lineWidth = size;
            ctx.lineCap = 'round';
            ctx.stroke();
        }
    }
    
    // 绘图函数
    function draw(e) {
        if (!isDrawing) return;
        
        const rect = canvas.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const y = e.clientY - rect.top;
        
        if (e.type === 'touchmove') {
            // 触摸事件处理
            const touch = e.touches[0];
            const touchX = touch.clientX - rect.left;
            const touchY = touch.clientY - rect.top;
            
            drawSymmetricalLine(lastX, lastY, touchX, touchY, brushSize, currentColor);
            
            lastX = touchX;
            lastY = touchY;
        } else {
            // 鼠标事件处理
            drawSymmetricalLine(lastX, lastY, x, y, brushSize, currentColor);
            
            lastX = x;
            lastY = y;
        }
        
        e.preventDefault();
    }
    
    // 事件监听器设置
    function setupEventListeners() {
        // 鼠标事件
        canvas.addEventListener('mousedown', (e) => {
            isDrawing = true;
            const rect = canvas.getBoundingClientRect();
            lastX = e.clientX - rect.left;
            lastY = e.clientY - rect.top;
        });
        
        canvas.addEventListener('mousemove', draw);
        canvas.addEventListener('mouseup', () => isDrawing = false);
        canvas.addEventListener('mouseout', () => isDrawing = false);
        
        // 触摸事件（移动设备支持）
        canvas.addEventListener('touchstart', (e) => {
            isDrawing = true;
            const rect = canvas.getBoundingClientRect();
            const touch = e.touches[0];
            lastX = touch.clientX - rect.left;
            lastY = touch.clientY - rect.top;
            e.preventDefault();
        });
        
        canvas.addEventListener('touchmove', draw);
        canvas.addEventListener('touchend', () => isDrawing = false);
        
        // 颜色选择
        document.querySelectorAll('.color-option').forEach(option => {
            option.addEventListener('click', () => {
                document.querySelector('.color-option.active').classList.remove('active');
                option.classList.add('active');
                currentColor = option.getAttribute('data-color');
                console.log('颜色已更改为:', currentColor);
            });
        });
        
        // 画笔大小
        const brushSizeSlider = document.getElementById('brush-size');
        const brushSizeValue = document.getElementById('brush-size-value');
        
        brushSizeSlider.addEventListener('input', () => {
            brushSize = brushSizeSlider.value;
            brushSizeValue.textContent = brushSize;
        });
        
        // 对称轴数
        const symmetrySlider = document.getElementById('symmetry');
        const symmetryValue = document.getElementById('symmetry-value');
        
        symmetrySlider.addEventListener('input', () => {
            symmetry = symmetrySlider.value;
            symmetryValue.textContent = symmetry;
            drawCenterLines();
        });
        
        // 清除画布
        document.getElementById('clear-btn').addEventListener('click', () => {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            drawCenterLines();
        });
        
        // 下载图像
        document.getElementById('download-btn').addEventListener('click', () => {
            const link = document.createElement('a');
            link.download = 'symmetry-art.png';
            link.href = canvas.toDataURL();
            link.click();
        });
        
        // AI图像匹配
        document.getElementById('match-btn').addEventListener('click', async () => {
            const matchBtn = document.getElementById('match-btn');
            const matchResult = document.getElementById('match-result');
            const resultContent = document.getElementById('result-content');
            
            // 显示加载状态
            matchBtn.textContent = '匹配中...';
            matchBtn.disabled = true;
            
            try {
                // 获取画布图像数据
                const imageData = canvas.toDataURL('image/png');
                
                // 发送到后端进行匹配
                const response = await fetch('/api/match', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ image: imageData })
                });
                
                const result = await response.json();
                
                if (result.success) {
                    const match = result.match;
                    resultContent.innerHTML = `
                        <div class="match-info">
                            <h4>最匹配的图像</h4>
                            <p><strong>文件名:</strong> ${match.filename}</p>
                            <p><strong>相似度:</strong> ${match.similarity.toFixed(2)}%</p>
                            <p><strong>汉明距离:</strong> ${match.distance}</p>
                        </div>
                    `;
                    matchResult.style.display = 'block';
                } else {
                    resultContent.innerHTML = `
                        <div class="match-error">
                            <p>${result.message}</p>
                        </div>
                    `;
                    matchResult.style.display = 'block';
                }
            } catch (error) {
                console.error('匹配错误:', error);
                resultContent.innerHTML = `
                    <div class="match-error">
                        <p>匹配失败: ${error.message}</p>
                    </div>
                `;
                matchResult.style.display = 'block';
            } finally {
                // 恢复按钮状态
                matchBtn.textContent = 'AI图像匹配';
                matchBtn.disabled = false;
            }
        });
    }
    
    // 初始化
    function init() {
        resizeCanvas();
        window.addEventListener('resize', resizeCanvas);
        setupEventListeners();
        
        // 初始绘制参考线
        drawCenterLines();
    }
    
    // 启动应用
    init();
});
