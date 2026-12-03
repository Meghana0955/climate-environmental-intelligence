import { AuthForm } from "@/components/AuthForm";

export const metadata = { title: "Sign in — Climate Almanac" };

export default function LoginPage() {
  return <AuthForm mode="login" />;
}
