import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { projectService } from '../services/projectService';
import type { WorkspaceRole } from '../types';
import { useToast } from '../hooks/useToast';

export const useWorkspaceMembers = (workspaceId: number | undefined) => {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  const query = useQuery({
    queryKey: ['workspaces', workspaceId, 'members'],
    queryFn: () => projectService.getWorkspaceMembers(workspaceId!),
    enabled: !!workspaceId,
  });

  const addMemberMutation = useMutation({
    mutationFn: ({ email }: { email: string }) => projectService.addWorkspaceMember(workspaceId!, email),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workspaces', workspaceId, 'members'] });
      toast('Successfully added user to workspace.', 'success');
    },
    onError: (error: any) => {
      const message = error.response?.data?.detail || 'Failed to add member.';
      toast(message, 'error');
    },
  });

  const updateRoleMutation = useMutation({
    mutationFn: ({ userId, role }: { userId: number; role: WorkspaceRole }) =>
      projectService.updateWorkspaceMemberRole(workspaceId!, userId, role),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workspaces', workspaceId, 'members'] });
      toast('Successfully updated member role.', 'success');
    },
    onError: (error: any) => {
      const message = error.response?.data?.detail || 'Failed to update role.';
      toast(message, 'error');
    },
  });

  const removeMemberMutation = useMutation({
    mutationFn: ({ userId }: { userId: number }) => projectService.removeWorkspaceMember(workspaceId!, userId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workspaces', workspaceId, 'members'] });
      toast('Successfully removed member from workspace.', 'success');
    },
    onError: (error: any) => {
      const message = error.response?.data?.detail || 'Failed to remove member.';
      toast(message, 'error');
    },
  });

  return {
    members: query.data || [],
    isLoading: query.isLoading,
    isError: query.isError,
    error: query.error,
    addMember: addMemberMutation.mutate,
    isAdding: addMemberMutation.isPending,
    updateRole: updateRoleMutation.mutate,
    isUpdating: updateRoleMutation.isPending,
    removeMember: removeMemberMutation.mutate,
    isRemoving: removeMemberMutation.isPending,
  };
};
