import {useEffect, useRef} from 'react';
import Plotly from 'plotly.js-dist-min';

export const PlotlyChart = ({data}: { data: any }) => {
    const containerRef = useRef<HTMLDivElement>(null!);

    useEffect(() => {
        if (containerRef.current && data) {
            // 响应式配置：让图表填充容器
            const layout = {
                ...data.layout,
                autosize: true,
                margin: {l: 0, r: 0, b: 0, t: 40}
            };
            const config = {responsive: true, displayModeBar: false};

            Plotly.newPlot(containerRef.current, data.data, layout, config);
        }

        // 清理函数，防止内存泄漏
        return () => {
            if (containerRef.current) Plotly.purge(containerRef.current);
        };
    }, [data]);

    return <div ref={containerRef} style={{width: '100%', height: '300px'}}/>;
};