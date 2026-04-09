import cv2
import numpy as np


def detect_grid_orb_with_mask(img, orb, grid=(4, 4)):
    """
    使用 Mask 掩模在网格内提取特征，确保特征点均匀分布。
    """
    h, w = img.shape[:2]
    dy, dx = h // grid[0], w // grid[1]
    # 特征点列表
    all_kp = []
    # 特征描述子列表
    all_des = []

    for r in range(grid[0]):
        for c in range(grid[1]):
            mask = np.zeros((h, w), dtype=np.uint8)
            y_start = r * dy
            # 最后一个网格处理余数像素，防止边缘漏掉
            y_end = (r + 1) * dy if r != grid[0] - 1 else h
            x_start = c * dx
            x_end = (c + 1) * dx if c != grid[1] - 1 else w

            mask[y_start:y_end, x_start:x_end] = 255
            # 只在掩模区域检测
            kp, des = orb.detectAndCompute(img, mask)

            if kp and des is not None:
                all_kp.extend(kp)
                all_des.append(des)

    if not all_des:
        # 什么都没提取到
        return [], None

    # 返回垂直堆叠的图像
    return all_kp, np.vstack(all_des)


def register_images(temp_img_list, grid=(5, 5), orb_features_per_grid=300, transform_matched=5):
    # 以第一张图为全局尺寸基准，强制对齐图片大小
    target_h, target_w = temp_img_list[0].shape[:2]
    # img_list是统一大小后的图片列表
    img_list = []
    for img in temp_img_list:
        if img.shape[:2] != (target_h, target_w):
            # cv2.INTER_AREA是一种在裁剪图片时使用的插值算法，使得图片大小改变后不是简单的舍弃某一部分，而是在对原图进行“总结分析”之后决定最后生成什么样的图
            # 比如6*6大小缩减为3*3，后者一个像素对应原来2*2个像素，那么就可以取平均值
            img = cv2.resize(img, (target_w, target_h), interpolation=cv2.INTER_AREA)
        img_list.append(img)
    img_num = len(img_list)

    # ORB特征检测器
    # nfeatures每个区域最大的特征点的数量，用来控制特征点的密度
    # patvhSize*patchSize大小的图像来计算描述子
    # edgeThreshold 为检测出来的特征点至少距离图像边界的距离
    orb = cv2.ORB_create(nfeatures=orb_features_per_grid, patchSize=31, edgeThreshold=10)

    all_kp, all_des = [], []
    print(f"正在提取网格特征 ({grid[0]}x{grid[1]})...")
    for img in img_list:
        kp, des = detect_grid_orb_with_mask(img, orb, grid)
        all_kp.append(kp)
        all_des.append(des)
    # 网格化只是为了保证特征点分布在不同区域，而不是说按照每个区域去最后配准，最后配准是用knn以图像为单位寻找最合适的

    # 选举基准图
    # 建立一个暴力匹配器，去匹配特征子，以汉明距离为度量，单向匹配
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
    match_matrix = np.zeros((img_num, img_num))
    for i in range(img_num):
        for j in range(i + 1, img_num):
            if all_des[i] is not None and all_des[j] is not None:
                matches = bf.match(all_des[i], all_des[j])
                match_matrix[i, j] = len(matches)
                match_matrix[j, i] = match_matrix[i, j]

    # 将match_matrix按行方向求和，表示第i张图片与其他所有图片的总的相似度
    # 然后从中选择数值最大也就是相似度最高的作为基准图
    base_id = np.argmax(np.sum(match_matrix, axis=1))
    print(f"选举基准图")

    # 基准图的一些参数
    ref_img = img_list[base_id]
    ref_kp, ref_des = all_kp[base_id], all_des[base_id]
    h, w = ref_img.shape[:2]

    # 配准
    aligned_images_list = [ref_img]
    print("正在进行图像对齐...")

    for i in range(img_num):
        if i == base_id or all_des[i] is None:
            continue
        # 这里不适用 bf.match 而是 bf.knnMatch (k=2)
        # k=2 表示对每个特征点返回最相似的两个匹配项
        # 注意，ref_res和all_des[i]都是一个图像内所有描述子，每个描述子含有很多特征点，从这些特征点中选择两个最匹配的
        raw_matches = bf.knnMatch(all_des[i], ref_des, k=2)

        # knn主要是为了应用 Lowe's Ratio Test 筛选
        good_matches = []
        ratio_thresh = 0.75

        for m_n in raw_matches:
            # m_n是一个列表
            # 确保返回了两个匹配点（有时特征点太少可能只返回一个）
            if len(m_n) == 2:
                m, n = m_n
                if m.distance < ratio_thresh * n.distance:
                    good_matches.append(m)
        if len(good_matches) > transform_matched:
            # 经knn和比率筛选后的源图像与目标图像的匹配点的坐标，reshape为指定格式
            src_pts = np.float32([all_kp[i][m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)
            dst_pts = np.float32([ref_kp[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)
            # 用坐标计算单应性矩阵，得到变换关系
            M, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 2.0)
            if M is not None:
                # 显式指定输出尺寸为 (w, h)，确保每一帧变换后 shape 完全一致
                aligned = cv2.warpPerspective(img_list[i], M, (w, h), flags=cv2.INTER_CUBIC)
                # 双重保险：检查对齐后的 shape 是否与基准图完全一致
                if aligned.shape == ref_img.shape:
                    aligned_images_list.append(aligned)

    # 把图像摆好之后，堆在一起——中值堆叠
    if len(aligned_images_list) > 1:
        print(f"正在执行中值堆叠 (共 {len(aligned_images_list)} 张)...")
        stack = np.stack(aligned_images_list, axis=0)
        final_result = np.median(stack, axis=0).astype(np.uint8)
        print(f"ORB配准处理完成!")
        return final_result
    else:
        print("配准失败，未能对齐任何图像。")
        return None
