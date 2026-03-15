import { create } from 'zustand';
import { workspaceApi } from './apiService';

export interface Project {
  id: string;
  name: string;
  description: string;
  owner: string;
  organization?: string;
  start_date?: string;
  created_at: string;
}

interface ProjectState {
  projects: Project[];
  activeProjectId: string | null;
  addProject: (project: Omit<Project, 'id' | 'created_at'>) => void;
  setActiveProject: (id: string) => void;
  loadProjects: () => Promise<void>;
}

export const useProjectStore = create<ProjectState>((set) => ({
  projects: [
    {
      id: 'proj-1',
      name: 'المشروع الأساسي',
      description: 'مشروع تجريبي لاستعراض النظام',
      owner: 'مهندس النظام',
      organization: 'Department',
      start_date: '2026-01-01',
      created_at: new Date().toISOString()
    }
  ],
  activeProjectId: 'proj-1',
  loadProjects: async () => {
    try {
      const projects = await workspaceApi.getProjects();
      if(projects.length) set({ projects, activeProjectId: projects[0].id });
    } catch (e) { console.error(e) }
  },
  addProject: (proj) => {
    workspaceApi.createProject(proj).catch(console.error);
    set((state) => {
    const newProj = {
      ...proj,
      id: `proj-${Date.now()}`,
      created_at: new Date().toISOString()
    };
    return {
      projects: [newProj, ...state.projects],
      activeProjectId: newProj.id
    };
  });
  },
  setActiveProject: (id) => set({ activeProjectId: id })
}));
