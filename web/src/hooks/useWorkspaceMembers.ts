import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { projectService } from '../services/projectService';
import type { WorkspaceMember, WorkspaceRole } from '../types';
import { useToast } from '../components/ui/use-toast';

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
      toast({
        title: 'Member Added',
        description: 'Successfully added user to workspace.',
      });
    },
    onError: (error: any) => {
      const message = error.response?.data?.detail || 'Failed to add member.';
      toast({
        title: 'Error Adding Member',
        description: message,
        variant: 'destructive',
      });
    },
  });

  const updateRoleMutation = useMutation({
    mutationFn: ({ userId, role }: { userId: number; role: WorkspaceRole }) =>
      projectService.updateWorkspaceMemberRole(workspaceId!, userId, role),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workspaces', workspaceId, 'members'] });
      toast({
        title: 'Role Updated',
        description: 'Successfully updated member role.',
      });
    },
    onError: (error: any) => {
      const message = error.response?.data?.detail || 'Failed to update role.';
      toast({
        title: 'Error Updating Role',
        description: message,
        variant: 'destructive',
      });
    },
  });

  const removeMemberMutation = useMutation({
    mutationFn: ({ userId }: { userId: number }) => projectService.removeWorkspaceMember(workspaceId!, userId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workspaces', workspaceId, 'members'] });
      toast({
        title: 'Member Removed',
        description: 'Successfully removed member from workspace.',
      });
    },
    onError: (error: any) => {
      const message = error.response?.data?.detail || 'Failed to remove member.';
      toast({
        title: 'Error Removing Member',
        description: message,
        variant: 'destructive',
      });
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
