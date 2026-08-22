import * as React from 'react';
import { useState } from 'react';
import { useWorkspaceMembers } from '../hooks/useWorkspaceMembers';
import { useAuth } from '../hooks/useAuth';
import { useProjectStore } from '../store/projectStore';
import { canAdminister } from '../utils/rbac';
import { WorkspaceRole } from '../types';

export const WorkspaceSettings: React.FC = () => {
  const { user } = useAuth();
  const workspaceId = useProjectStore((state) => state.activeWorkspace?.id);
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
    return <div className="p-6">No workspace selected.</div>;
  }

  if (isLoading) {
    return <div className="p-6">Loading members...</div>;
  }

  if (isError) {
    return <div className="p-6 text-red-500">Failed to load workspace members.</div>;
  }

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <h1 className="text-2xl font-bold mb-6">Workspace Settings</h1>

      <div className="bg-white rounded-lg shadow p-6 mb-8">
        <h2 className="text-lg font-semibold mb-4">Members</h2>

        {isAdmin && (
          <form onSubmit={handleAddMember} className="flex gap-4 mb-6">
            <input
              type="email"
              value={newEmail}
              onChange={(e) => setNewEmail(e.target.value)}
              placeholder="user@example.com"
              className="flex-1 px-4 py-2 border rounded-md"
              required
            />
            <button
              type="submit"
              disabled={isAdding}
              className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50"
            >
              Add Member
            </button>
          </form>
        )}

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b">
                <th className="py-3 px-4">Email</th>
                <th className="py-3 px-4">Role</th>
                <th className="py-3 px-4">Joined</th>
                {isAdmin && <th className="py-3 px-4">Actions</th>}
              </tr>
            </thead>
            <tbody>
              {members.map((member) => (
                <tr key={member.user_id} className="border-b last:border-0 hover:bg-gray-50">
                  <td className="py-3 px-4">{member.email}</td>
                  <td className="py-3 px-4">
                    {isAdmin ? (
                      <select
                        value={member.role}
                        onChange={(e) =>
                          updateRole({ userId: member.user_id, role: e.target.value as WorkspaceRole })
                        }
                        className="px-2 py-1 border rounded"
                      >
                        <option value="admin">Admin</option>
                        <option value="member">Member</option>
                        <option value="viewer">Viewer</option>
                      </select>
                    ) : (
                      <span className="capitalize">{member.role}</span>
                    )}
                  </td>
                  <td className="py-3 px-4">{new Date(member.joined_at).toLocaleDateString()}</td>
                  {isAdmin && (
                    <td className="py-3 px-4">
                      <button
                        onClick={() => removeMember({ userId: member.user_id })}
                        className="text-red-600 hover:text-red-800"
                        title="Remove Member"
                      >
                        Remove
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
