import cv2
import numpy as np


class ImagePreprocessor:
    @staticmethod
    def homomorphic_filter(img, d0, rl, rh, c):
        # TODO: 滤波结果怎么样才算是好？如何定义这个标准？

        rows, cols = img.shape
        # 计算出傅里叶变换的最优尺寸
        new_rows = cv2.getOptimalDFTSize(rows)
        new_cols = cv2.getOptimalDFTSize(cols)
        # 扩充图片，补0
        # img_padded = cv2.copyMakeBorder(img, 0, new_rows - rows, 0, new_cols - cols,
        #                                 cv2.BORDER_CONSTANT, value=[0])
        """
        这里千万不能补0，要不然有严重的边缘振铃效应
        """
        img_padded = cv2.copyMakeBorder(img, 0, new_rows - rows, 0, new_cols - cols, cv2.BORDER_REFLECT)
        # 对数变换
        img_log = np.log1p(np.array(img_padded, dtype=np.float32))
        # 快速傅里叶变换
        dft = np.fft.fft2(img_log)
        # 把低频移动到中心
        dft_shift = np.fft.fftshift(dft)
        # 生成一个以中心为原点的坐标系
        y, x = np.ogrid[-new_rows // 2: new_rows // 2, -new_cols // 2: new_cols // 2]
        # 计算每个像素点到中心的距离的平方：像素每个元素自己平方得到新的矩阵，然后两个矩阵广播相加
        # 主要用到了numpy的广播机制
        dist_sq = x * x + y * y
        # 高频滤波器，用一个高斯核平滑一下，然后加上rl保留背景亮度而不是直接变成0
        h_filter = (rh - rl) * (1 - np.exp(-c * (dist_sq / (d0 ** 2)))) + rl
        # 频率域滤波：生成一个与图片相同大小的滤波器，并对频率分量重新加权分配
        dft_filtered = dft_shift * h_filter
        # 逆变换
        img_return = np.fft.ifft2(np.fft.ifftshift(dft_filtered))
        # 取傅里叶变换后的实部（忽略虚部误差）并取指数
        img_exp = np.expm1(np.real(img_return))
        # 还原为原来大小，切片语法省略0
        img_back = img_exp[:rows, :cols]
        # 归一化到 0-255
        img_norm = cv2.normalize(img_back, None, 0.0, 255.0, cv2.NORM_MINMAX)
        return img_norm.astype(np.uint8)

    def process(self, src, d0, rl, rh, c, clip_limit, tile_size):
        # 灰度化 (Gray = 0.299*R + 0.587*G + 0.114*B)
        gray = cv2.cvtColor(src, cv2.COLOR_BGR2GRAY)
        # 同态滤波
        homo = self.homomorphic_filter(gray, d0, rl, rh, c)
        # CLAHE :限制对比度自适应直方图均衡化
        # clahe_tool = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_size)
        # clahe_img = clahe_tool.apply(homo)
        return homo


def pre_process(image_files, d0=30, rl=0.8, rh=1.2, c=1.21, clip_limit=2.0, tile_size=(8, 8)):
    """
    :param image_files: 传入的图片列表
    :param d0:截止频率，即我们人为定义的高低频的分界点
    :param rl:低频增益。小于1说明是削弱低频，越小则越削弱
    :param rh:高频增益。
    :param c:锐化系数。
    :param clip_limit:CLAHE的对比度限制阈值
    :param tile_size:CLAHE的局部窗口大小
    :return:
    """
    preprocessor = ImagePreprocessor()
    processed_results = []
    # 获取路径文件夹下所有文件
    # image_files = [file for file in os.listdir(input_dir) if file.lower().endswith(extensions)]
    print(f"开始处理{len(image_files)} 张图片...")

    for file in image_files:
        try:
            processed_img = preprocessor.process(file, d0, rl, rh, c, clip_limit, tile_size)
            if processed_img is not None:
                processed_results.append(processed_img)
            else:
                print(f"某张图片无效")
        except Exception as e:
            print(f"处理图片时出错: {e}")
    print("--- 所有图片处理完毕 ---")
    return processed_results
