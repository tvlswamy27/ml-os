import * as React from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Lock, KeyRound } from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent, CardFooter, CardDescription } from "../components/Card";
import { Button } from "../components/Button";
import { Input } from "../components/Input";
import { useToast } from "../hooks";

export const ResetPassword: React.FC = () => {
  const { toast } = useToast();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token");

  const [password, setPassword] = React.useState("");
  const [confirmPassword, setConfirmPassword] = React.useState("");
  const [isLoading, setIsLoading] = React.useState(false);
  const [isSuccess, setIsSuccess] = React.useState(false);

  React.useEffect(() => {
    if (!token) {
      toast("Invalid or missing reset token.", "error");
    }
  }, [token, toast]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) {
      toast("Reset token is missing. Please use the link from your email.", "error");
      return;
    }
    if (!password || !confirmPassword) {
      toast("Please fill in all fields.", "error");
      return;
    }
    if (password !== confirmPassword) {
      toast("Passwords do not match.", "error");
      return;
    }

    try {
      setIsLoading(true);
      const res = await fetch("/api/auth/reset-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token, new_password: password }),
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Failed to reset password");
      }

      setIsSuccess(true);
      toast(data.message, "success");
      setTimeout(() => {
        navigate("/login");
      }, 2000);
    } catch (error: any) {
      toast(error.message, "error");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-[80vh] flex items-center justify-center px-4 select-none">
      <Card className="w-full max-w-sm bg-card/45 border-border shadow-lg">
        <CardHeader className="text-center space-y-2 pb-6 border-b border-border/10">
          <div className="flex justify-center mb-1">
            <div className="p-1.5 rounded bg-primary/10 border border-primary/20">
              <KeyRound className="h-5 w-5 text-primary" />
            </div>
          </div>
          <CardTitle className="text-md font-bold tracking-tight text-foreground">Set New Password</CardTitle>
          <CardDescription>Enter your new password below.</CardDescription>
        </CardHeader>
        
        <form onSubmit={handleSubmit}>
          <CardContent className="space-y-4 pt-6 text-left">
            {/* New Password */}
            <div className="space-y-1.5">
              <label htmlFor="password" className="text-xs font-mono font-medium text-muted-foreground">
                New Password
              </label>
              <div className="relative">
                <Lock className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
                <Input
                  id="password"
                  type="password"
                  className="pl-10 text-xs h-9"
                  placeholder="••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  disabled={isSuccess}
                />
              </div>
            </div>

            {/* Confirm Password */}
            <div className="space-y-1.5">
              <label htmlFor="confirmPassword" className="text-xs font-mono font-medium text-muted-foreground">
                Confirm Password
              </label>
              <div className="relative">
                <Lock className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
                <Input
                  id="confirmPassword"
                  type="password"
                  className="pl-10 text-xs h-9"
                  placeholder="••••••••"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  disabled={isSuccess}
                />
              </div>
            </div>
          </CardContent>

          <CardFooter className="flex flex-col space-y-3 pt-2">
            <Button type="submit" className="w-full text-xs h-9" disabled={isLoading || isSuccess || !token}>
              {isLoading ? "Saving..." : isSuccess ? "Success!" : "Reset Password"}
            </Button>
            <div className="text-[11px] text-muted-foreground text-center">
              Remembered it?{" "}
              <Link to="/login" className="text-primary hover:underline">
                Sign In
              </Link>
            </div>
          </CardFooter>
        </form>
      </Card>
    </div>
  );
};
export default ResetPassword;
