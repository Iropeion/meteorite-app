import {Binary, BarChart3, Boxes} from 'lucide-react';
import React from "react";
import {ResultCard} from "./ResultCard.tsx";

export const AnalysisGrid = ({isLoading, results, onSelectImage}: {
    isLoading: boolean,
    results: any,
    onSelectImage: (data: any, title: string, isPlotly: boolean) => void
}) => (
    <div className="analysis-grid">
        <ResultCard
            title="边缘检测与标注"
            Icon={Binary}
            image={results?.detected}
            isLoading={isLoading}
            onSelect={() => results?.detected && onSelectImage(results.detected, "边缘检测与标注", false)}
        />
        <ResultCard
            title="角度分布直方图"
            Icon={BarChart3}
            image={results?.chart}
            isLoading={isLoading}
            onSelect={() => results?.chart && onSelectImage(results.chart, "角度分布直方图", false)}
        />
        <ResultCard
            title="3D 投影拟合结果"
            Icon={Boxes}
            image={results?.result_3d} // 这里传的是后端 json.loads 后的对象
            isLoading={isLoading}
            isPlotly={true}            // 显式声明这是 Plotly 模式
            onSelect={() => results?.result_3d && onSelectImage(results.result_3d, "3D 投影拟合结果", true)}/>
    </div>
);