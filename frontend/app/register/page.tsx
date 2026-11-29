"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";
import FuturisticCanvas from "@/components/FuturisticCanvas";

export default function RegisterPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [fullName, setFullName] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (localStorage.getItem("token")) {
      router.push("/dashboard");
    }
  }, [router]);

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      await api.post("/auth/register", {
        email,
        password,
        full_name: fullName,
      });

      const formData = new FormData();
      formData.append("username", email);
      formData.append("password", password);

      const response: { access_token: string } = await api.post("/auth/login", formData);
      localStorage.setItem("token", response.access_token);

      const userProfile = await api.get("/auth/me");
      localStorage.setItem("user", JSON.stringify(userProfile));

      router.push("/dashboard");
    } catch (err: any) {
      setError(err.message || "Failed to register. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-[#000000] text-white font-sans relative overflow-hidden px-4 selection:bg-white selection:text-black">
      {/* Interactive 3D futuristic particle mesh background */}
      <FuturisticCanvas />

      {/* Background Static Grid */}
      <div className="absolute inset-0 bg-grid-static [mask-image:radial-gradient(ellipse_60%_50%_at_50%_50%,#000_70%,transparent_100%)] pointer-events-none" />

      {/* Auth Card (Black with White Line Border & Deep Shadow) */}
      <div className="black-card w-full max-w-md p-8 sm:p-10 rounded-2xl relative z-10 space-y-6">
        <div className="text-center space-y-2">
          <div className="w-10 h-10 mx-auto rounded-lg bg-white flex items-center justify-center font-black text-black text-lg shadow-sm mb-3">
            K
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            Create Account
          </h1>
          <p className="text-white/50 text-xs font-normal">
            Join your enterprise knowledge workspace
          </p>
        </div>

        {error && (
          <div role="alert" className="p-3 rounded-lg border border-red-500/30 bg-red-500/10 text-red-300 text-xs text-center font-medium">
            {error}
          </div>
        )}

        <form onSubmit={handleRegister} className="space-y-4">
          <div>
            <label className="block text-white/60 text-xs font-medium uppercase tracking-wider mb-2" htmlFor="name">
              Full Name
            </label>
            <input
              id="name"
              type="text"
              autoComplete="name"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Aditya Sharma"
              className="w-full px-3.5 py-2.5 rounded-lg input-static text-xs font-medium"
            />
          </div>

          <div>
            <label className="block text-white/60 text-xs font-medium uppercase tracking-wider mb-2" htmlFor="email">
              Email Address
            </label>
            <input
              id="email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@company.com"
              className="w-full px-3.5 py-2.5 rounded-lg input-static text-xs font-medium"
            />
          </div>

          <div>
            <label className="block text-white/60 text-xs font-medium uppercase tracking-wider mb-2" htmlFor="password">
              Password
            </label>
            <div className="relative">
              <input
              id="password"
              type={showPassword ? "text" : "password"}
              autoComplete="new-password"
              required
              minLength={6}
              aria-describedby="password-hint"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full pl-3.5 pr-14 py-2.5 rounded-lg input-static text-xs font-medium"
            />
              <button
                type="button"
                onClick={() => setShowPassword((v) => !v)}
                aria-pressed={showPassword}
                aria-label="Show password"
                className="absolute inset-y-0 right-0 px-3.5 text-[11px] font-medium text-white/60 hover:text-white cursor-pointer"
              >
                {showPassword ? "Hide" : "Show"}
              </button>
            </div>
            <p id="password-hint" className="mt-1.5 text-white/50 text-[11px]">
              At least 6 characters.
            </p>
          </div>

          <button
            type="submit"
            disabled={loading}
            aria-busy={loading}
            className="w-full py-3 rounded-lg btn-white font-bold text-xs flex items-center justify-center gap-2 cursor-pointer shadow-md mt-2 disabled:opacity-70 disabled:cursor-not-allowed"
          >
            {loading ? (
              <>
                <span className="w-4 h-4 border-2 border-black/30 border-t-black rounded-full animate-spin" aria-hidden="true" />
                <span className="sr-only">Creating account…</span>
              </>
            ) : (
              "Get Started"
            )}
          </button>
        </form>

        <div className="pt-4 border-t border-white/10 text-center text-xs text-white/50">
          Already registered?{" "}
          <Link href="/login" className="font-semibold text-white hover:underline transition-colors">
            Sign in
          </Link>
        </div>
      </div>
    </div>
  );
}
