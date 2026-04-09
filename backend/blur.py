import cv2
import numpy as np


def blur_mosaic(img, first_blur=(5, 5), feather_amount=15, mosaic_size=4):
    # --- 第一步：提取高亮区域掩模 ---
    if len(img.shape) == 3:
        channels = img.shape[2]
    else:
        channels = 1

        # --- 第一步：提取高亮区域掩模 ---
    if channels == 3:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    else:
        gray = img
    # 改为95%亮度
    threshold_value = np.percentile(gray, 95)
    _, mask = cv2.threshold(gray, threshold_value, 255, cv2.THRESH_BINARY)

    # 膨胀处理，扩大覆盖范围
    kernel = np.ones((5, 5), np.uint8)
    expanded_mask = cv2.dilate(mask, kernel, iterations=2)

    # --- 第二步：第一次全局模糊 ---
    base_img = cv2.blur(img, first_blur)

    # --- 第三步：核心逻辑 - 涂黑并制作马赛克 ---
    # 1. 在模糊底图的基础上，先把高亮区域涂成纯黑 (满足你的“先涂黑”要求)
    black_patched_img = base_img.copy()
    # 简单高效，会将选中的 B、G、R 全部设为 0
    black_patched_img[expanded_mask == 255] = 0

    # 2. 对这个“带黑块”的图进行马赛克处理
    # 这样马赛克区域就会包含黑色的像素块，形成深色马赛克质感
    h, w = black_patched_img.shape[:2]
    temp = cv2.resize(black_patched_img, (w // mosaic_size, h // mosaic_size), interpolation=cv2.INTER_LINEAR)
    mosaic_source = cv2.resize(temp, (w, h), interpolation=cv2.INTER_NEAREST)

    # --- 第四步：羽化混合 (替代原代码的第四步全局模糊) ---
    # 计算羽化遮罩
    if feather_amount % 2 == 0: feather_amount += 1
    alpha_single = cv2.GaussianBlur(expanded_mask.astype(float), (feather_amount, feather_amount), 0) / 255.0
    # 修正关键点：动态合并 alpha 通道
    if channels == 3:
        alpha = cv2.merge([alpha_single, alpha_single, alpha_single])
    else:
        alpha = alpha_single

    # 执行混合：非高亮区保留 base_img，高亮区过渡到 mosaic_source
    final_result = base_img.astype(float) * (1.0 - alpha) + mosaic_source.astype(float) * alpha
    final_result = np.clip(final_result, 0, 255).astype(np.uint8)

    return final_result
