import cv2
import numpy as np
from scipy.signal import find_peaks
from scipy.optimize import minimize
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import plotly.graph_objects as go
import plotly.io as pio


def detect_lines_lsd(original_img, img, min_length=20, bin_size=4):
    if img is None:
        return None, None, None

    if len(img.shape) == 3:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    else:
        gray = img

    lsd = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD)
    lines, width, prec, nfa = lsd.detect(gray)

    if lines is None:
        return None, None, None

    line_img = original_img.copy()
    if len(line_img.shape) == 2:
        line_img = cv2.cvtColor(line_img, cv2.COLOR_GRAY2BGR)

    # 绘制底色绿线
    for line in lines:
        x1, y1, x2, y2 = line[0]
        if np.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2) > min_length:
            cv2.line(line_img, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 1)

    # 1. 角度统计
    angles_all = []
    weights_all = []
    for line in lines:
        x1, y1, x2, y2 = line[0]
        length = np.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
        if length > min_length:
            angle = np.degrees(np.arctan2(y2 - y1, x2 - x1)) % 180
            angles_all.append(angle)
            weights_all.append(length)

    if not angles_all:
        return None, line_img, np.array([])

    counts, bin_edges = np.histogram(angles_all, bins=np.arange(0, 181, bin_size), weights=weights_all)
    # 将直方图复制一份拼接在后面，模拟周期性循环
    # 1. 扩展数组
    extended_counts = np.tile(counts, 3)  # 扩展成 3 倍 [0-180, 180-360, 360-540]

    # 2. 寻找峰值
    # 关键：设置合适的 distance，不要用 1，建议设为 15-20 度对应的 bin 数
    peak_dist_bins = max(1, int(15 / bin_size))
    peaks_ext, _ = find_peaks(extended_counts, distance=peak_dist_bins, prominence=np.max(counts) * 0.05)

    # 3. 筛选位于“中间”那段 180 度里的峰值
    # 这样既考虑了前后的回环，又不用担心重复
    num_bins = len(counts)
    valid_peaks = [p - num_bins for p in peaks_ext if num_bins <= p < 2 * num_bins]

    # 4. 如果中间段没凑够，再从全局去重补齐（保险措施）
    if len(valid_peaks) < 4:
        for p in peaks_ext:
            real_p = p % num_bins
            if real_p not in valid_peaks:
                valid_peaks.append(real_p)

    # 5. 排序取前 4
    valid_peaks = np.array(valid_peaks)
    top_indices = valid_peaks[np.argsort(counts[valid_peaks])[::-1][:4]]
    chosen_angles_deg = bin_edges[top_indices] + (bin_size / 2)

    # 2. 空间位置统计（核心修正）
    representative_lines = []
    diag_len = np.sqrt(gray.shape[0] ** 2 + gray.shape[1] ** 2)

    print("-" * 30)
    print(f"系统检测到的 4 个主方向角度 (单位: 度):")
    for i, angle in enumerate(chosen_angles_deg):
        print(f"方向 {i+1}: {angle:.2f}°")
    print("-" * 30)

    for target_angle_deg in chosen_angles_deg:
        # 修正：OpenCV y轴向下，计算rho时考虑符号
        theta_rad = np.radians(target_angle_deg + 90)

        direction_segments = []
        rhos = []
        seg_weights = []

        for line in lines:
            x1, y1, x2, y2 = line[0]
            length = np.sqrt((x2 - x1)**2 + (y2 - y1)**2)
            angle = np.degrees(np.arctan2(y2 - y1, x2 - x1)) % 180

            diff = abs(angle - target_angle_deg)
            if diff < 4.0 or (180 - diff) < 4.0:
                # 统一使用中点计算投影
                mx, my = (x1 + x2) / 2, (y1 + y2) / 2
                # 核心修正：使用满足图像坐标系的 rho 公式
                # 或者通过向量法：点到直线的距离
                rho = mx * np.cos(theta_rad) + my * np.sin(theta_rad)

                direction_segments.append(line[0])
                rhos.append(rho)
                seg_weights.append(length)

        if not rhos: continue

        # 增加 Rho 直方图的分辨率
        rho_bins_count = max(50, int(diag_len // 5)) # 固定一个较大的值或者用 diag_len / 5
        rho_counts, rho_bins = np.histogram(rhos, bins=rho_bins_count, weights=seg_weights)

        best_rho_idx = np.argmax(rho_counts)
        best_rho = (rho_bins[best_rho_idx] + rho_bins[best_rho_idx+1]) / 2

        # 降低容差，只找真正共线的线段 (建议设为 15-30)
        rho_tol = 30
        cluster_pts = []
        for i, r in enumerate(rhos):
            if abs(r - best_rho) < rho_tol:
                cluster_pts.append((direction_segments[i][0], direction_segments[i][1]))
                cluster_pts.append((direction_segments[i][2], direction_segments[i][3]))

        if cluster_pts:
            pts = np.array(cluster_pts)
            # 根据角度选择主轴方向排序，防止红线长度缩水
            if 45 < target_angle_deg < 135: # 趋向垂直
                p1 = pts[np.argmin(pts[:, 1])]
                p2 = pts[np.argmax(pts[:, 1])]
            else: # 趋向水平
                p1 = pts[np.argmin(pts[:, 0])]
                p2 = pts[np.argmax(pts[:, 0])]
            representative_lines.append((p1, p2))

    # 绘制红色代表线
    for p1, p2 in representative_lines:
        cv2.line(line_img, (int(p1[0]), int(p1[1])), (int(p2[0]), int(p2[1])), (0, 0, 255), 3)

    # 3. 统计图表
    fig = plt.figure(figsize=(12, 6))
    ax1 = fig.add_subplot(1, 2, 1)
    ax1.bar(bin_edges[:-1], counts, width=bin_size, align='edge', color='seagreen', edgecolor='white')
    ax1.set_title(f'Detected {len(representative_lines)} Main Directions')

    ax2 = fig.add_subplot(1, 2, 2, projection='polar')
    ax2.bar(np.radians(bin_edges[:-1]), counts, width=np.radians(bin_size), align='edge', color='seagreen', alpha=0.8)

    fig.tight_layout()
    return fig, line_img, np.radians(np.sort(chosen_angles_deg))


def run_inversion(obs_four_angles):
    # 1. 确保输入的是 4 个角
    if len(obs_four_angles) != 4:
        print(f"警告：观测角数量为 {len(obs_four_angles)}，不是 4 个。")

    # 2. 核心步骤：把观测到的 4 个角也转换成 6 个角
    # 这样 obs_six 的形状就是 (6,) 了
    obs_six = get_six_inter_angles(obs_four_angles)

    print(f"转换后的观测数据维度: {obs_six.shape}")  # 应该是 (6,)

    # 3. 传给 minimize
    res = minimize(
        objective,
        x0=[0.5, 0.5],
        args=(obs_six,),  # 注意：这里传的是转换后的 6 维数据
        bounds=[(0, np.pi), (0, 2 * np.pi)]
    )
    return res


def objective(x, obs_data):
    theo_four = get_theoretical_angles(x)
    if len(theo_four) < 4: return 1e6
    theo_six = get_six_inter_angles(theo_four)
    return np.sum((theo_six - obs_data) ** 2)


def get_theoretical_angles(params):
    theta, phi = params
    normals = np.array([[1, 1, 1], [1, 1, -1], [1, -1, 1], [1, -1, -1]]) / np.sqrt(3)
    nz = np.array([np.sin(theta) * np.cos(phi), np.sin(theta) * np.sin(phi), np.cos(theta)])
    # 构建切面本地坐标系
    nx = np.cross(nz, [0, 0, 1]) if abs(nz[2]) < 0.9 else np.cross(nz, [0, 1, 0])
    nx /= np.linalg.norm(nx)
    ny = np.cross(nz, nx)
    theoretical = []
    for n in normals:
        L = np.cross(n, nz)
        if np.linalg.norm(L) > 1e-6:
            L /= np.linalg.norm(L)
            ang = np.arctan2(np.dot(L, ny), np.dot(L, nx)) % np.pi
            theoretical.append(ang)
    return np.sort(theoretical)


def get_six_inter_angles(angles_rad):
    angles = np.sort(angles_rad)
    inter_angles = []
    for i in range(len(angles)):
        for j in range(i + 1, len(angles)):
            diff = (angles[j] - angles[i]) % np.pi
            if diff > np.pi / 2: diff = np.pi - diff
            inter_angles.append(diff)
    return np.sort(inter_angles)


def show_only_3d_result(best_params):
    print(f"--- Debug Graphics ---")
    print(f"Type: {type(best_params)}")
    print(f"Value: {best_params}")

    theta, phi = best_params
    fig = plt.figure(figsize=(8, 8))
    ax = fig.add_subplot(111, projection='3d')

    # 1. 绘制正八面体 (参考系)
    v = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]])
    faces = [[v[0], v[2], v[4]], [v[0], v[3], v[4]], [v[1], v[2], v[4]], [v[1], v[3], v[4]],
             [v[0], v[2], v[5]], [v[0], v[3], v[5]], [v[1], v[2], v[5]], [v[1], v[3], v[5]]]
    # 八面体外壳设为极淡的灰色
    ax.add_collection3d(Poly3DCollection(faces, facecolors='cyan', alpha=0.05, edgecolors='gray', linewidths=0.5))

    # 2. 绘制反演出的切面 (红色半透明)
    nz = np.array([np.sin(theta) * np.cos(phi), np.sin(theta) * np.sin(phi), np.cos(theta)])
    x, y = np.meshgrid(np.linspace(-1.2, 1.2, 10), np.linspace(-1.2, 1.2, 10))
    if abs(nz[2]) > 0.05:
        z = (-nz[0] * x - nz[1] * y) / nz[2]
        ax.plot_surface(x, y, z, color='red', alpha=0.6, antialiased=True)

    # 设置视角与标签
    ax.set_xlim([-1.2, 1.2])
    ax.set_ylim([-1.2, 1.2])
    ax.set_zlim([-1.2, 1.2])
    ax.set_title(f"Inferred Octahedral Section\nTheta={np.degrees(theta):.1f}°, Phi={np.degrees(phi):.1f}°")
    ax.axis('off')  # 隐藏坐标轴，突出几何体
    return fig


def show_only_3d_result_plotly(best_params):
    theta, phi = best_params

    # 1. 准备正八面体数据 (保持不变，这是核心参考系)
    v = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]])
    i = [0, 0, 1, 1, 0, 0, 1, 1]
    j = [2, 3, 2, 3, 2, 3, 2, 3]
    k = [4, 4, 4, 4, 5, 5, 5, 5]

    octahedron = go.Mesh3d(
        x=v[:, 0], y=v[:, 1], z=v[:, 2],
        i=i, j=j, k=k,
        color='cyan',
        opacity=0.15,
        flatshading=True,
        name="Octahedron"
    )

    # 2. 准备切面数据 - 解除 Z 轴限制
    nz = np.array([np.sin(theta) * np.cos(phi), np.sin(theta) * np.sin(phi), np.cos(theta)])

    # 稍微加大采样网格，确保切面能完全覆盖八面体范围
    grid_res = 25
    # 将范围稍微扩大到 -1.5 到 1.5，确保视觉上切面穿透了八面体
    x_range = np.linspace(-1.5, 1.5, grid_res)
    y_range = np.linspace(-1.5, 1.5, grid_res)
    x, y = np.meshgrid(x_range, y_range)

    traces = [octahedron]

    if abs(nz[2]) > 0.001:  # 降低阈值，允许更垂直的平面显示
        z = (-nz[0] * x - nz[1] * y) / nz[2]

        # --- 【解禁】删掉之前对 z > 1.2 或 z < -1.2 赋为 nan 的代码 ---
        # 现在的 z 会根据数学公式自然延伸

        section = go.Surface(
            x=x, y=y, z=z,
            colorscale=[[0, 'red'], [1, 'red']],
            opacity=0.6,
            showscale=False,
            name="Inferred Section",
            # 增加平滑度
            contours=dict(x=dict(highlight=False), y=dict(highlight=False), z=dict(highlight=False))
        )
        traces.append(section)

    # 3. 配置布局 - 解除坐标轴固定范围限制
    layout = go.Layout(
        title=f"Inferred Octahedral Section<br>Theta={np.degrees(theta):.1f}°, Phi={np.degrees(phi):.1f}°",
        scene=dict(
            # 将 range 设置为 None，Plotly 会根据数据自动缩放
            xaxis=dict(visible=True, title='X', range=None),
            yaxis=dict(visible=True, title='Y', range=None),
            zaxis=dict(visible=True, title='Z', range=None),
            aspectmode='data'  # 'data' 模式会根据实际数值比例显示，不强行压缩成正方体
        ),
        margin=dict(l=0, r=0, b=0, t=50),
        # 开启交互配置，允许自由旋转
        hovermode='closest'
    )

    fig = go.Figure(data=traces, layout=layout)
    return pio.to_json(fig)
