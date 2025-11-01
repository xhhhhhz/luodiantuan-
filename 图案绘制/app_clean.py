#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import base64
import io
from typing import Dict, List, Tuple
from flask import Flask, request, jsonify
from flask_cors import CORS
from PIL import Image
import numpy as np

app = Flask(__name__)
CORS(app)

class ImageMatcher:
    def __init__(self):
        # 黑白图库根目录与子目录映射
        self.bw_root_dir = os.path.join(os.path.dirname(__file__), '黑白')
        self.mode_to_dirname = {
            'grid': '44',      # 网格4x4 对应 44 文件夹
            'vertical': '4',   # 纵向四列 对应 4 文件夹
            'radial': 'radial', # 轴对称 对应 radial 文件夹
        }

        # 缓存
        self.bw_hashes_by_mode: Dict[str, Dict[str, str]] = {k: {} for k in self.mode_to_dirname}
        # 最近返回结果，避免连续重复（每种模式最多记最近3个）
        self.recent_returns_by_mode: Dict[str, List[str]] = {k: [] for k in self.mode_to_dirname}

        self.load_bw_libraries()
    
    # 已移除透明图库加载逻辑
    
    def simple_hash(self, image):
        """简化的哈希算法，专注于边缘和轮廓"""
        # 调整到合适大小
        image = image.resize((16, 16), Image.Resampling.LANCZOS)
        
        # 转换为灰度
        if image.mode != 'L':
            image = image.convert('L')
        
        # 转换为numpy数组
        img_array = np.array(image)
        
        # 计算平均值用于阈值
        avg = np.mean(img_array)
        
        # 生成哈希
        hash_bits = []
        for i in range(16):
            for j in range(16):
                if i < img_array.shape[0] and j < img_array.shape[1]:
                    hash_bits.append(1 if img_array[i, j] > avg else 0)
                else:
                    hash_bits.append(0)
        
        return ''.join(map(str, hash_bits))

    def shape_hash(self, image: Image.Image) -> str:
        """颜色不敏感的形状哈希：二值化+缩放+边缘/结构信息"""
        # 转灰度
        g = image.convert('L')
        # 自适应阈值：用Otsu近似（中位+std作为阈值简化）
        arr = np.array(g, dtype=np.uint8)
        thresh = int(np.clip(np.median(arr) + 0.25 * arr.std(), 32, 224))
        bw = (arr < thresh).astype(np.uint8) * 255
        # 统一到 64x64，保留整体结构
        im = Image.fromarray(bw).resize((64, 64), Image.Resampling.LANCZOS)
        a = np.array(im, dtype=np.uint8)
        # 简单边缘检测：分别计算x和y方向的梯度
        dx = np.zeros_like(a, dtype=np.float32)
        dy = np.zeros_like(a, dtype=np.float32)
        dx[:, 1:] = np.abs(np.diff(a, axis=1).astype(np.float32))
        dy[1:, :] = np.abs(np.diff(a, axis=0).astype(np.float32))
        # 合并梯度
        edge_mag = np.sqrt(dx**2 + dy**2)
        edge = (edge_mag > 32).astype(np.uint8)
        # 下采样到 16x16 作为哈希
        edge_im = Image.fromarray((edge * 255).astype(np.uint8)).resize((16, 16), Image.Resampling.LANCZOS)
        ea = np.array(edge_im)
        avg = ea.mean()
        bits = (ea > avg).astype(np.uint8).flatten()
        return ''.join('1' if b else '0' for b in bits)
    
    def hamming_distance(self, hash1, hash2):
        """计算汉明距离"""
        if len(hash1) != len(hash2):
            return float('inf')
        return sum(c1 != c2 for c1, c2 in zip(hash1, hash2))
    
    # find_best_match 已移除（不再使用透明图库）

    def load_bw_libraries(self) -> None:
        """加载黑白图库（按模式）"""
        for mode, dname in self.mode_to_dirname.items():
            folder = os.path.join(self.bw_root_dir, dname)
            hashes: Dict[str, str] = {}
            if not os.path.exists(folder):
                print(f"黑白库[{mode}] 文件夹不存在: {folder}")
                self.bw_hashes_by_mode[mode] = hashes
                continue
            if not os.path.isdir(folder):
                print(f"黑白库[{mode}] 路径不是文件夹: {folder}")
                self.bw_hashes_by_mode[mode] = hashes
                continue
            try:
                file_list = os.listdir(folder)
                print(f"黑白库[{mode}] 文件夹内文件列表: {file_list}")
                for fn in file_list:
                    # 排除隐藏文件和文件夹
                    if fn.startswith('.'):
                        continue
                    if not fn.lower().endswith(('.png', '.jpg', '.jpeg', '.webp', '.bmp')):
                        print(f"跳过非图片文件: {fn}")
                        continue
                    path = os.path.join(folder, fn)
                    try:
                        with Image.open(path) as im:
                            h = self.shape_hash(im)
                            hashes[fn] = h
                            print(f"✓ 成功加载: {fn}")
                    except Exception as e:
                        print(f"✗ 加载失败 {fn}: {type(e).__name__}: {e}")
            except Exception as e:
                print(f"读取文件夹失败 {folder}: {type(e).__name__}: {e}")
            self.bw_hashes_by_mode[mode] = hashes
            print(f"黑白库[{mode}] 总计已加载 {len(hashes)} 张: {folder}")

    def find_bw_best_match(self, mode: str, user_image: Image.Image):
        """在指定黑白库中匹配（忽略颜色）"""
        if mode not in self.bw_hashes_by_mode:
            return None
        ref = self.bw_hashes_by_mode[mode]
        if not ref or len(ref) == 0:
            return None
        user_h = self.shape_hash(user_image)
        # 计算所有距离并排序（vertical 模式为避免并列，加入极小扰动）
        distances: List[Tuple[str, float]] = []
        for fn, h in ref.items():
            base_d = self.hamming_distance(user_h, h)
            jitter = 0.0
            if mode == 'vertical':
                import random as _r
                jitter = _r.random() * 1e-3  # 极小扰动，打散相同距离
            distances.append((fn, float(base_d) + jitter))
        distances.sort(key=lambda x: x[1])

        # 避免连续重复：优先选择不在最近列表中的最佳项
        recent = set(self.recent_returns_by_mode.get(mode, []))
        chosen_fn = None
        chosen_d = None
        # 在前K名内挑选，优先非recent
        K = 5 if len(distances) >= 5 else max(1, len(distances))
        topk = distances[:K]
        pool = [(fn, d) for fn, d in topk if fn not in recent]
        import random
        if pool:
            chosen_fn, chosen_d = random.choice(pool)
        else:
            # 如果前K都在recent里，从前K随机选一个
            if topk:
                chosen_fn, chosen_d = random.choice(topk)

        if chosen_fn is None:
            return None

        # 记录最近结果，最多3个
        history = self.recent_returns_by_mode.setdefault(mode, [])
        history.append(chosen_fn)
        if len(history) > 3:
            del history[0:len(history)-3]

        maxd = len(user_h)
        similarity = max(0.0, (maxd - float(chosen_d)) / maxd * 100)
        return { 'filename': chosen_fn, 'similarity': similarity, 'distance': chosen_d, 'source': 'bw' }
    
    def get_image_base64(self, filename: str, source: str, mode: str = None):
        """获取图片的base64数据"""
        try:
            if source == 'bw' and mode:
                # 黑白库图片
                folder_name = self.mode_to_dirname.get(mode, 'radial')
                folder_path = os.path.join(self.bw_root_dir, folder_name)
                img_path = os.path.join(folder_path, filename)
                if os.path.exists(img_path):
                    with Image.open(img_path) as img:
                        # 强制裁剪/填充为正方形（纯黑白），确保右侧展示不变形
                        square_img = self.ensure_square_bw(img)
                        buffered = io.BytesIO()
                        square_img.save(buffered, format="PNG")
                        img_str = base64.b64encode(buffered.getvalue()).decode()
                        return f"data:image/png;base64,{img_str}"
        except Exception as e:
            print(f"获取图片base64失败 {filename}: {e}")
        return None

    def ensure_square_bw(self, im: Image.Image, bg_is_white: bool = True) -> Image.Image:
        """返回正方形纯黑白图。中心填充成正方形后二值化。"""
        # 转灰度
        g = im.convert('L')
        # 统一画布为正方形
        w, h = g.size
        side = max(w, h)
        bg = 255 if bg_is_white else 0
        canvas = Image.new('L', (side, side), color=bg)
        canvas.paste(g, ((side - w)//2, (side - h)//2))
        # 自适应阈值后，强制纯黑白
        arr = np.array(canvas, dtype=np.uint8)
        thresh = int(np.clip(np.median(arr) + 0.25 * arr.std(), 32, 224))
        bw = (arr < thresh).astype(np.uint8) * 255
        return Image.fromarray(bw, mode='L')

    def validate_bw_folder(self, folder: str, fix: bool = False) -> Tuple[List[str], List[str]]:
        """验证文件是否正方形纯黑白。返回 (非符合列表, 修复列表)。"""
        not_ok: List[str] = []
        fixed: List[str] = []
        if not os.path.isdir(folder):
            return not_ok, fixed
        for fn in os.listdir(folder):
            if not fn.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.webp')):
                continue
            path = os.path.join(folder, fn)
            try:
                with Image.open(path) as im:
                    w, h = im.size
                    arr = np.array(im.convert('L'))
                    # 检查是否只有0/255两阶
                    unique_vals = np.unique(arr)
                    is_bw = set(unique_vals.tolist()).issubset({0, 255})
                    is_square = (w == h)
                    if is_bw and is_square:
                        continue
                    not_ok.append(fn)
                    if fix:
                        out = self.ensure_square_bw(im)
                        # 保存成PNG保证灰度纯度
                        out.save(path.replace('\r', ''), format='PNG')
                        fixed.append(fn)
            except Exception as e:
                print(f"验证失败 {path}: {e}")
                not_ok.append(fn)
        return not_ok, fixed

# 创建匹配器实例
matcher = ImageMatcher()

@app.route('/api/status', methods=['GET'])
def status():
    """API状态检查"""
    return jsonify({
        'status': 'running',
        'bw_loaded': { k: len(v) for k, v in matcher.bw_hashes_by_mode.items() }
    })

@app.route('/api/reload', methods=['GET', 'POST'])
def reload():
    """重新加载参考图像"""
    matcher.load_bw_libraries()
    return jsonify({
        'success': True,
        'message': f'重新加载完成：黑白库 { {k: len(v) for k, v in matcher.bw_hashes_by_mode.items()} }',
    })

@app.route('/api/match', methods=['POST', 'OPTIONS'])
def match_image():
    """兼容旧接口：等价于 /api/match_bw 的 radial 模式，仅从黑白库匹配。"""
    if request.method == 'OPTIONS':
        return '', 200
    try:
        data = request.get_json() or {}
        if 'image' not in data:
            return jsonify({'success': False, 'error': '没有提供图像数据'}), 400
        img_b64 = data['image'].split(',')[1]
        image_bytes = base64.b64decode(img_b64)
        im = Image.open(io.BytesIO(image_bytes))
        result = matcher.find_bw_best_match('radial', im)
        if not result:
            return jsonify({'success': False, 'error': '黑白图库 [radial] 为空，请先添加图片到 黑白/radial'}), 404
        image_base64 = matcher.get_image_base64(result['filename'], 'bw', 'radial')
        if image_base64:
            result['image_data'] = image_base64
        return jsonify({'success': True, 'match': result})
    except Exception as e:
        print('match (compat) error:', e)
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/match_bw', methods=['POST', 'OPTIONS'])
def match_bw():
    """黑白图库匹配（忽略颜色）。需要传入 mode: 'grid'、'vertical' 或 'radial'。"""
    if request.method == 'OPTIONS':
        return '', 200
    try:
        data = request.get_json() or {}
        mode = data.get('mode')
        if mode not in matcher.mode_to_dirname:
            return jsonify({'success': False, 'error': '参数mode需为 grid、vertical 或 radial'}), 400
        if 'image' not in data:
            return jsonify({'success': False, 'error': '没有提供图像数据'}), 400
        img_b64 = data['image'].split(',')[1]
        image_bytes = base64.b64decode(img_b64)
        im = Image.open(io.BytesIO(image_bytes))
        # 从对应黑白库匹配；不再回退到透明图库
        result = matcher.find_bw_best_match(mode, im)
        if not result:
            folder_name = matcher.mode_to_dirname.get(mode, mode)
            folder_path = os.path.join(matcher.bw_root_dir, folder_name)
            loaded_count = len(matcher.bw_hashes_by_mode.get(mode, {}))
            return jsonify({
                'success': False, 
                'error': f"黑白图库 [{mode}] 为空（已加载 {loaded_count} 张），请先添加图片到 黑白/{folder_name} 文件夹。当前路径: {folder_path}"
            }), 404
        
        # 获取图片的base64数据，避免路径问题（只可能来自黑白库）
        image_base64 = matcher.get_image_base64(result['filename'], 'bw', mode)
        if image_base64:
            result['image_data'] = image_base64
        
        return jsonify({'success': True, 'match': result})
    except Exception as e:
        import traceback
        print('=' * 60)
        print('match_bw error:', e)
        print('错误详情:')
        traceback.print_exc()
        print('=' * 60)
        return jsonify({
            'success': False, 
            'error': f'服务器错误: {str(e)}',
            'type': type(e).__name__
        }), 500

@app.route('/api/validate_bw', methods=['POST', 'GET'])
def validate_bw():
    """验证黑白库是否为正方形纯黑白。POST可传 fix=true 自动修复。支持所有模式文件夹。"""
    try:
        fix = False
        if request.method == 'POST':
            body = request.get_json() or {}
            fix = bool(body.get('fix'))
        reports = {}
        total_fixed = 0
        total_bad = 0
        for mode, dname in matcher.mode_to_dirname.items():
            folder = os.path.join(matcher.bw_root_dir, dname)
            not_ok, fixed = matcher.validate_bw_folder(folder, fix=fix)
            reports[mode] = {
                'folder': folder,
                'not_ok': not_ok,
                'fixed': fixed,
            }
            total_fixed += len(fixed)
            total_bad += len(not_ok)
        if fix:
            # 重新加载黑白库
            matcher.load_bw_libraries()
        return jsonify({'success': True, 'total_bad': total_bad, 'total_fixed': total_fixed, 'reports': reports})
    except Exception as e:
        print('validate_bw error:', e)
        return jsonify({'success': False, 'error': str(e)}), 500

# 添加静态文件服务，提供图片访问
@app.route('/黑白/<folder>/<filename>')
def serve_bw_image(folder, filename):
    """提供黑白图库图片，支持子文件夹路径如 黑白/44/filename.png"""
    from flask import send_from_directory, abort
    folder_path = os.path.join(matcher.bw_root_dir, folder)
    if os.path.exists(folder_path):
        return send_from_directory(folder_path, filename)
    abort(404)

# 已移除透明图片静态路由

if __name__ == '__main__':
    print("=" * 60)
    print("启动AI图像匹配系统...")
    print("=" * 60)
    print("仅使用黑白图库：grid(44)、vertical(4)、radial(radial)")
    print()
    
    # 检查图库状态
    total_loaded = sum(len(v) for v in matcher.bw_hashes_by_mode.values())
    if total_loaded == 0:
        print("⚠️  警告: 图库为空！")
        print("   请确保以下文件夹存在并包含图片:")
        for mode, dname in matcher.mode_to_dirname.items():
            folder = os.path.join(matcher.bw_root_dir, dname)
            exists = os.path.exists(folder)
            count = len(matcher.bw_hashes_by_mode[mode])
            status = "✓" if count > 0 else "✗"
            print(f"   {status} {mode:10s} → 黑白/{dname:10s} (已加载: {count:3d} 张) [{folder}]")
    else:
        print(f"✓ 图库已加载: {total_loaded} 张图片")
        for mode, dname in matcher.mode_to_dirname.items():
            count = len(matcher.bw_hashes_by_mode[mode])
            if count > 0:
                print(f"   - {mode:10s}: {count:3d} 张")
    
    print()
    print("服务器地址: http://localhost:5000")
    print("API测试: http://localhost:5000/api/status")
    print("按 Ctrl+C 停止服务器")
    print("=" * 60)
    print()
    
    try:
        app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
    except OSError as e:
        if "Address already in use" in str(e) or "地址已在使用" in str(e):
            print()
            print("❌ 错误: 端口5000已被占用！")
            print("   请执行以下操作之一:")
            print("   1. 关闭占用5000端口的程序")
            print("   2. 或修改 app_clean.py 最后一行，将 port=5000 改为其他端口")
            print()
            input("按回车键退出...")
        else:
            raise

