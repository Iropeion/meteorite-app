import type {BackendResponse} from '../types/meteorite';

interface Props {
    data: BackendResponse['analysis_data'];
}

export const DataPanel = ({data}: Props) => (
    <div className="data-panel">
        <h3>📊 综合算法指标</h3>
        <div className="data-grid">
            <div className="data-item">
                <span>识别到的线段数量:</span> <strong>共{data.counts} 条</strong>
            </div>
            <div className="data-item">
                <span>线段角度为:</span>
                <div style={{display: 'inline-flex', gap: '10px', flexWrap: 'wrap'}}>
                    {data.angles.map((angle, index) => (
                        <strong key={index} style={{fontWeight: 'bold'}}>
                            {angle}<sup>°</sup>
                        </strong>
                    ))}
                </div>
            </div>
            <div className="data-item">
                <span>处理状态:</span>
                <strong style={{color: '#2ecc71'}}>{data.status}</strong>
            </div>
        </div>
        {data.angles_summary && (
            <div className="data-footer">
                <small>角度摘要: {data.angles_summary}</small>
            </div>
        )}
    </div>
);