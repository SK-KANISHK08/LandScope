import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import api from '../services/api';
import type { Project } from '../types';
import { useAuth } from './AuthContext';

interface ProjectContextType {
  projects: Project[];
  selectedProject: Project | null;
  setSelectedProject: (project: Project | null) => void;
  refreshProjects: () => Promise<void>;
  loadingProjects: boolean;
}

const ProjectContext = createContext<ProjectContextType | undefined>(undefined);

export const ProjectProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user } = useAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProject, setSelectedProjectState] = useState<Project | null>(null);
  const [loadingProjects, setLoadingProjects] = useState(false);

  const refreshProjects = useCallback(async () => {
    if (!user) return;
    setLoadingProjects(true);
    try {
      const res = await api.get<Project[]>('/projects');
      setProjects(res.data);
      setSelectedProjectState((prev) => {
        if (prev) {
          const updated = res.data.find((p) => p.id === prev.id);
          if (updated) return updated;
        }
        return res.data.length > 0 ? res.data[0] : null;
      });
    } finally {
      setLoadingProjects(false);
    }
  }, [user]);

  useEffect(() => {
    if (user) {
      refreshProjects();
    } else {
      setProjects([]);
      setSelectedProjectState(null);
    }
  }, [user, refreshProjects]);

  const setSelectedProject = (project: Project | null) => {
    setSelectedProjectState(project);
  };

  return (
    <ProjectContext.Provider
      value={{ projects, selectedProject, setSelectedProject, refreshProjects, loadingProjects }}
    >
      {children}
    </ProjectContext.Provider>
  );
};

export const useProject = () => {
  const ctx = useContext(ProjectContext);
  if (!ctx) throw new Error('useProject must be used within ProjectProvider');
  return ctx;
};