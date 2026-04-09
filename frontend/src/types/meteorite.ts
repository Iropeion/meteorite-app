export interface BackendResponse {
    images: {
        chart: string;
        detected: string;
        result_3d: any;
    };
    analysis_data: {
        crater_count: number;
        average_diameter: string;
        status: string;
        angles_summary?: string;
    };
}