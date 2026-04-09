import {UploadCloud} from 'lucide-react';
import {type DragEvent, useRef} from 'react';
import {motion} from 'framer-motion';
import '../App.css';

interface Props {
    onFilesSelect: (files: FileList | null) => void;
}

export const UploadSection = ({onFilesSelect}: Props) => {
    const fileInputRef = useRef<HTMLInputElement>(null!);

    const handleDrop = (e: DragEvent) => {
        e.preventDefault();
        onFilesSelect(e.dataTransfer.files);
    };

    return (
        // 2. 将 div 改为 motion.div，并增加 layoutId
        <motion.div
            className="upload-section"
            onClick={() => fileInputRef.current.click()}
            onDragOver={(e) => e.preventDefault()}
            onDrop={handleDrop}
            // 3. 增加退出动画，防止瞬间消失导致生硬
            exit={{opacity: 0, scale: 0.95}}
            transition={{type: "spring", stiffness: 130, damping: 30}}
        >
            <UploadCloud className="upload-icon"/>
            <p>点击或拖拽多张陨石切片图片到此处</p>
            <span className="upload-hint">支持多选上传 (JPG, PNG)</span>
            <input
                type="file"
                ref={fileInputRef}
                onChange={(e) => onFilesSelect(e.target.files)}
                accept="image/*"
                multiple
                hidden
            />
        </motion.div>
    );
};