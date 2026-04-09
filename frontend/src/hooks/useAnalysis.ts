import { useState } from 'react';
import type { BackendResponse } from '../types/meteorite';

export const useAnalysis = () => {
    const [previews, setPreviews] = useState<string[]>([]);
    const [results, setResults] = useState<BackendResponse['images'] | null>(null);
    const [analysisData, setAnalysisData] = useState<BackendResponse['analysis_data'] | null>(null);
    const [isLoading, setIsLoading] = useState<boolean>(false);
    const [error, setError] = useState<string | null>(null);

    // 清除状态
    const reset = () => {
        setPreviews([]);
        setResults(null);
        setAnalysisData(null);
        setError(null);
    };

    // 核心处理逻辑
    const uploadAndProcess = async (files: FileList | null) => {
        if (!files || files.length === 0) {
            setError('请上传有效的图片文件');
            return;
        }

        const fileArray = Array.from(files);

        // 1. 验证文件类型
        if (fileArray.some(f => !f.type.startsWith('image/'))) {
            setError('请确保所有上传的文件均为图片');
            return;
        }

        // 2. 初始化状态
        setError(null);
        setResults(null);
        setAnalysisData(null);

        // 生成本地预览
        const urls = fileArray.map(file => URL.createObjectURL(file));
        setPreviews(urls);

        // 3. 执行上传
        setIsLoading(true);
        const formData = new FormData();
        fileArray.forEach(file => formData.append('files', file));

        try {
            const response = await fetch('/api/process', {
                method: 'POST',
                body: formData,
            });

            if (!response.ok) {
                let msg = `处理失败 (Status: ${response.status})`;
                if (response.status === 413) msg = '图片文件过大，请压缩后重试';
                if (response.status === 500) msg = '服务器内部错误，请检查后端算法';
                throw new Error(msg);
            }

            const data: BackendResponse = await response.json();

            // 4. 更新分析结果
            setResults(data.images);
            setAnalysisData(data.analysis_data);
        } catch (err) {
            setError(err instanceof Error ? err.message : '未知错误');
            // 如果出错，清空预览以便用户重新尝试
            setPreviews([]);
        } finally {
            setIsLoading(false);
        }
    };

    return {
        previews,
        results,
        analysisData,
        isLoading,
        error,
        uploadAndProcess,
        reset
    };
};