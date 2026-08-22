import type { WorkspaceRole } from '../types';

export const canView = (role?: WorkspaceRole): boolean => {
  return role === 'admin' || role === 'member' || role === 'viewer';
};

export const canOperate = (role?: WorkspaceRole): boolean => {
  return role === 'admin' || role === 'member';
};

export const canAdminister = (role?: WorkspaceRole): boolean => {
  return role === 'admin';
};
