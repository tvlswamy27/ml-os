import * as React from 'react';
import { useState } from 'react';
import { useWorkspaceMembers } from '../hooks/useWorkspaceMembers';
import { useAuth } from '../hooks/useAuth';
import { useProjectStore } from '../store/projectStore';
import { canAdminister } from '../utils/rbac';
import type { WorkspaceRole } from '../types';
import { Card, CardHeader, CardTitle, CardContent } from '../components/Card';
import { Button } from '../components/Button';
import { Input } from '../components/Input';
import { AlertCircle } from 'lucide-react';

export const WorkspaceSettings: React.FC = () => {
  const { user } = useAuth();
  const workspaceId = useProjectStore((state) => state.selectedWorkspaceId ?? undefined);
  const {
    members,
    isLoading,
    isError,
    addMember,
    isAdding,
    updateRole,
    removeMember,
  } = useWorkspaceMembers(workspaceId);

  const [newEmail, setNewEmail] = useState('');

  // Find current user's role to determine admin privileges
  const currentUserMember = members.find((m) => m.user_id === user?.id);
  const isAdmin = canAdminister(currentUserMember?.role);

  const handleAddMember = (e: React.FormEvent) => {
    e.preventDefault();
    if (newEmail) {
      addMember({ email: newEmail });
      setNewEmail('');
    }
  };

  if (!workspaceId) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[50vh] space-y-4 border border-dashed border-border rounded-lg p-12 text-center bg-card/10 select-none">
        <div className="space-y-1">
          <h2 className="text-sm font-semibold tracking-tight text-foreground">
            No Workspace Selected
          </h2>
          <p className="text-xs text-muted-foreground max-w-xs">
            Please use the workspace switcher to select a workspace.
          </p>
        </div>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="space-y-6 text-left animate-pulse p-6 max-w-4xl mx-auto">
        <div className="h-8 bg-secondary rounded w-1/4 mb-6" />
        <div className="h-64 bg-secondary rounded w-full" />
      </div>
    );
  }

  if (isError) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[50vh] space-y-4 border border-destructive/20 rounded-lg p-12 text-center bg-destructive/5 m-6">
        <div className="p-3 bg-destructive/10 border border-destructive/20 rounded-full text-destructive">
          <AlertCircle className="h-6 w-6" />
        </div>
        <div className="space-y-1">
          <h2 className="text-sm font-semibold tracking-tight text-destructive">
            Failed to Load Members
          </h2>
          <p className="text-xs text-muted-foreground max-w-xs">
            An error occurred while fetching workspace members.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 text-left p-6 max-w-4xl mx-auto">
      {/* Page Header */}
      <div className="border-b border-border pb-4">
        <h1 className="text-xl font-bold tracking-tight text-foreground font-sans">
          Workspace Settings
        </h1>
        <p className="text-xs text-muted-foreground">
          Manage workspace members and their roles.
        </p>
      </div>

      <Card className="bg-card/45">
        <CardHeader className="pb-3 border-b border-border/10">
          <CardTitle className="text-sm font-semibold tracking-tight text-foreground">Members</CardTitle>
        </CardHeader>
        <CardContent className="p-5">
          {isAdmin && (
            <form onSubmit={handleAddMember} className="flex gap-4 mb-6">
              <Input
                type="email"
                value={newEmail}
                onChange={(e) => setNewEmail(e.target.value)}
                placeholder="user@example.com"
                className="flex-1 text-xs h-9"
                required
              />
              <Button
                type="submit"
                disabled={isAdding}
                variant="primary"
                className="text-xs h-9 px-4 shrink-0"
              >
                {isAdding ? "Adding..." : "Add Member"}
              </Button>
            </form>
          )}

          <div className="overflow-x-auto border border-border/50 rounded-md">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-border/50 bg-muted/30 text-muted-foreground font-medium">
                  <th className="py-2.5 px-4">Email</th>
                  <th className="py-2.5 px-4">Role</th>
                  <th className="py-2.5 px-4">Joined</th>
                  {isAdmin && <th className="py-2.5 px-4 text-right">Actions</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-border/30">
              {members.map((member) => (
                <tr key={member.user_id} className="hover:bg-muted/10 transition-colors">
                  <td className="py-2.5 px-4 font-medium text-foreground">{member.email}</td>
                  <td className="py-2.5 px-4">
                    {isAdmin ? (
                      <select
                        value={member.role}
                        onChange={(e) =>
                          updateRole({ userId: member.user_id, role: e.target.value as WorkspaceRole })
                        }
                        className="px-2 py-1 border border-border rounded bg-background text-foreground text-xs"
                      >
                        <option value="admin">Admin</option>
                        <option value="member">Member</option>
                        <option value="viewer">Viewer</option>
                      </select>
                    ) : (
                      <span className="capitalize text-muted-foreground">{member.role}</span>
                    )}
                  </td>
                  <td className="py-2.5 px-4 text-muted-foreground font-mono">{new Date(member.joined_at).toLocaleDateString()}</td>
                  {isAdmin && (
                    <td className="py-2.5 px-4 text-right">
                      {member.user_id !== user?.id && (
                        <Button
                          variant="destructive"
                          size="sm"
                          className="h-7 text-[10px]"
                          onClick={() => removeMember({ userId: member.user_id })}
                        >
                          Remove
                        </Button>
                      )}
                    </td>
                  )}
                </tr>
              ))}
              {members.length === 0 && (
                <tr>
                  <td colSpan={isAdmin ? 4 : 3} className="py-6 px-4 text-center text-muted-foreground italic">
                    No members found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};
