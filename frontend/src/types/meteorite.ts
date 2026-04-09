export interface BackendResponse {
    images: {
        chart: string;
        detected: string;
        result_3d: any;
    };
    analysis_data: {
        counts: number;
        angles: number[];
        status: string;
        angles_summary?: string;
    };
}