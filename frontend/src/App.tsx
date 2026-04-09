import {motion, AnimatePresence} from 'framer-motion';
import {Header} from './components/Header';
import {UploadSection} from './components/UploadSection';
import {AnalysisGrid} from './components/AnalysisGrid';
import {DataPanel} from './components/DataPanel';
import {useAnalysis} from './hooks/useAnalysis';
import './App.css';
import {useState} from 'react';
import {X} from 'lucide-react';
import {PlotlyChart} from "./components/PlotlyChart.tsx";

function App() {
    const {
        previews,
        results,
        analysisData,
        isLoading,
        error,
        uploadAndProcess,
        reset
    } = useAnalysis();
    // const [selectedImg, setSelectedImg] = useState<{ url: string, title: string } | null>(null);
    const [selectedImg, setSelectedImg] = useState<{
        data: string | any,
        title: string,
        isPlotly?: boolean
    } | null>(null);

    const handleSelectImage = (data: any, title: string, isPlotly: boolean = false) => {
        setSelectedImg({data, title, isPlotly});
    };

    return (
        <div className="app-container">
            <Header/>
            <main className="app-main">
                {/* 1. 处理上传与结果切换的 AnimatePresence */}
                {/*wait保证切换流畅，但是我感觉一般*/}
                <AnimatePresence mode="wait"><>
                    {previews.length === 0 ? (
                        <UploadSection key="upload-view" onFilesSelect={uploadAndProcess}/>
                    ) : (
                        <motion.div
                            key="results-view"
                            className="results-section"
                            initial={{opacity: 0}} animate={{opacity: 1}} exit={{opacity: 0}}
                        >
                            <aside className="original-gallery">
                                <h3>待处理序列 ({previews.length} 张)</h3>
                                <div className="gallery-track">
                                    {previews.map((url, i) => (
                                        <motion.div
                                            key={url}
                                            initial={{opacity: 0, scale: 0.5}}
                                            animate={{opacity: 1, scale: 1}}
                                            className="mini-preview-wrapper"
                                            transition={{type: "spring", stiffness: 130, damping: 30}}
                                        >
                                            <img src={url} alt="预览" className="mini-preview"/>
                                        </motion.div>
                                    ))}
                                </div>
                            </aside>
                            <div className="main-content-area">
                                {error && <div className="error-message">❌ {error}</div>}
                                <AnalysisGrid
                                    isLoading={isLoading}
                                    results={results}
                                    onSelectImage={handleSelectImage}
                                />
                                {analysisData && <DataPanel data={analysisData}/>}
                                <button className="btn-outline" onClick={reset}>重新上传分析</button>
                            </div>
                        </motion.div>
                    )}
                </>
                </AnimatePresence>
                {selectedImg && (
                    <div className="global-modal-root">
                        <motion.div
                            className="modal-b"
                            initial={{opacity: 0}}
                            animate={{opacity: 1}}
                            onClick={() => setSelectedImg(null)}
                        />
                        <div className="model-back-div">
                            {/* 核心动画容器 */}
                            <motion.div
                                // 关键点：如果是 Plotly，layoutId 使用固定字符串，避免传入 Object
                                layoutId={selectedImg.isPlotly ? "plotly-3d-result" : selectedImg.data}
                                style={{
                                    position: 'fixed',
                                    display: 'flex',
                                    flexDirection: 'column', // 让标题和关闭按钮有纵向排列空间
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    zIndex: 1000,
                                    // 注意：这里如果是 3D 图，需要开启 pointerEvents，否则无法交互（旋转）
                                    pointerEvents: selectedImg.isPlotly ? 'auto' : 'none'
                                }}
                                transition={{type: "spring", stiffness: 250, damping: 30}}
                            >
                                <>
                                    {selectedImg.isPlotly ? (
                                        /* --- 3D 渲染分支 --- */
                                        <div style={{
                                            width: '80vw',
                                            height: '70vh',
                                            background: 'rgba(255,255,255,0.05)',
                                            borderRadius: '12px'
                                        }}>
                                            <PlotlyChart data={selectedImg.data}/>
                                        </div>
                                    ) : (
                                        /* --- 普通图片分支 --- */
                                        <img
                                            src={selectedImg.data}
                                            alt={selectedImg.title}
                                            className="img-big"
                                        />
                                    )}
                                </>
                                {/* 关闭按钮 */}
                                <motion.button
                                    initial={{opacity: 0}}
                                    animate={{opacity: 1}}
                                    transition={{delay: 0.6}}
                                    className="modal-close-icon-btn"
                                    onClick={() => setSelectedImg(null)}
                                    style={{pointerEvents: 'auto'}} // 确保按钮始终可点
                                >
                                    <X size={24}/>
                                </motion.button>
                                <div className="modal-caption">{selectedImg.title}</div>
                            </motion.div>
                        </div>
                    </div>
                )}
            </main>
        </div>
    );
}

export default App;