import {Loader2} from "lucide-react";
import {PlotlyChart} from "./PlotlyChart.tsx";
import {motion} from "framer-motion";
import React from "react";
import './ResultCard.css'

interface CardProps {
    title: string;
    Icon: React.ElementType; // 接收组件类，注意首字母大写
    image?: string | any;
    isLoading: boolean;
    isPlotly?: boolean;// 新增：标识是否为 Plotly 图表
}

export const ResultCard = ({title, Icon, image, isLoading, isPlotly, onSelect}: CardProps & {
    onSelect: () => void
}) => {

    // 渲染核心内容
    const renderContent = () => {
        if (isLoading) {
            return <Loader2 className="spinning"/>;
        }

        if (!image) {
            return <div className="placeholder-text">等待算法分析...</div>;
        }

        // 情况 A: 3D 交互图表
        if (isPlotly) {
            return (
                <div className="plotly-wrapper" style={{width: '100%', height: '100%'}}>
                    <PlotlyChart data={image}/>
                </div>
            );
        }

        // 情况 B: 普通 Base64 图片
        return (
            <motion.img
                layoutId={image} // 依然使用 Base64 作为 ID
                src={image}
                alt={title}
            />
        );
    };

    return (
        <div className="result-card">
            <div className="card-header">
                <Icon size={18}/> {title}
            </div>
            <div
                className={`image-wrapper ${isPlotly ? 'no-zoom' : ''}`}
                onClick={() => {
                    // 如果是 Plotly，可能需要点击特定的“全屏”按钮而不是整个区域触发
                    // 因为 Plotly 内部有自己的旋转点击事件
                    if (!isLoading && image && !isPlotly) onSelect();
                }}
                style={{cursor: (!isPlotly && image) ? 'zoom-in' : 'default'}}
            >
                {renderContent()}
                {/* 仅在 3D 模式且加载完成后显示 */}
                {isPlotly && !isLoading && image && (
                    <button
                        className="expand-btn"
                        onClick={(e) => {
                            e.stopPropagation(); // 阻止事件冒泡，防止触发父级可能的点击
                            onSelect();
                        }}
                    >
                        🔍 查看大图/全屏
                    </button>
                )}
            </div>
        </div>
    );
};