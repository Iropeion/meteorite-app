import type { BackendResponse } from '../types/meteorite';

interface Props {
    data: BackendResponse['analysis_data'];
}

export const DataPanel = ({ data }: Props) => (
    <div className="data-panel">
        <h3>📊 综合算法指标</h3>
        <div className="data-grid">
            <div className="data-item">
                <span>识别陨石坑:</span> <strong>{data.crater_count} 个</strong>
            </div>
            <div className="data-item">
                <span>平均直径:</span> <strong>{data.average_diameter}</strong>
            </div>
            <div className="data-item">
                <span>处理状态:</span>
                <strong style={{ color: '#2ecc71' }}>{data.status}</strong>
            </div>
        </div>
        {data.angles_summary && (
            <div className="data-footer">
                <small>角度摘要: {data.angles_summary}</small>
            </div>
        )}
    </div>
);