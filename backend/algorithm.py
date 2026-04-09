import cv2
from backend.LSD_detect import detect_lines_lsd, run_inversion, show_only_3d_result, show_only_3d_result_plotly
from backend.ORB_mask_register import register_images
from backend.blur import blur_mosaic
from backend.pre_process import pre_process
import io
import base64
import matplotlib.pyplot as plt
import json


def process_meteorite_image(img_list):
    """
    你的核心算法函数。
    输入：图片列表
    输出：处理后的图片二进制数据，以及一些分析数据（JSON）
    """
    processed_images = pre_process(img_list)
    registered_img = register_images(processed_images)
    blured_img = blur_mosaic(registered_img)
    chart, detected_img, angles = detect_lines_lsd(registered_img, blured_img)
    best_fit = run_inversion(angles)
    img_3D_json = show_only_3d_result_plotly(best_fit.x)

    # 2. 定义辅助函数：统一转换图片为 Base64
    def to_base64(obj):
        if obj is None:
            return ""

        # 处理 Matplotlib Figure 对象
        if hasattr(obj, 'savefig'):
            buf = io.BytesIO()
            obj.savefig(buf, format='png', bbox_inches='tight')
            plt.close(obj)  # 释放内存，防止 Web 服务器崩溃
            binary_data = buf.getvalue()
            mime_type = "image/png"

        # 处理 OpenCV / Numpy ndarray
        else:
            _, buffer = cv2.imencode('.jpg', obj)
            binary_data = buffer.tobytes()
            mime_type = "image/jpeg"

        base64_str = base64.b64encode(binary_data).decode('utf-8')
        return f"data:{mime_type};base64,{base64_str}"

    # 模拟一些算法分析数据
    analysis_data = {
        "crater_count": 12,  # 模拟识别到的陨石坑数量
        "average_diameter": "4.5mm",  # 模拟平均直径
        "status": "Processed"
    }

    # 4. 统一打包返回
    return {
        "images": {
            "chart": to_base64(chart),  # 角度统计分布图
            "detected": to_base64(detected_img),  # LSD检测图
            # "result_3d": to_base64(img_3D)  # 3D 拟合结果图
            "result_3d": json.loads(img_3D_json)  # 3D 拟合结果图
        },
        "analysis_data": analysis_data
    }
