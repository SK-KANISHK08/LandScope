export type RoleName =
  | 'Administrator'
  | 'Project Planner'
  | 'Land Records Officer'
  | 'GIS Officer'
  | 'Department Reviewer';

export interface User {
  id: number;
  full_name: string;
  email: string;
  designation?: string;
  role_name: RoleName;
  department_name?: string;
  is_active: boolean;
}

export interface ProjectLocation {
  id?: number;
  start_location_name: string;
  destination_location_name: string;
  start_lat: number;
  start_lng: number;
  dest_lat: number;
  dest_lng: number;
  resolved_start_display?: string;
  resolved_dest_display?: string;
}

export interface Project {
  id: number;
  project_code: string;
  name: string;
  category: string;
  description?: string;
  responsible_department: string;
  infrastructure_type: string;
  corridor_width_m: number;
  estimated_length_km: number;
  required_land_area_ha: number;
  priority: string;
  estimated_budget_cr: number;
  start_date?: string;
  expected_completion_date?: string;
  status: string;
  is_demo_data: boolean;
  assigned_user_ids: number[];
  location?: ProjectLocation;
}

export interface DashboardSummary {
  kpis: {
    total_projects: number;
    projects_under_analysis: number;
    total_parcels_analysed: number;
    documents_uploaded: number;
    documents_awaiting_verification: number;
    high_risk_parcels: number;
    medium_risk_parcels: number;
    low_risk_parcels: number;
    estimated_affected_land_area_ha: number;
    pending_department_reviews: number;
    environmental_alerts: number;
  };
  data_note: string;
}