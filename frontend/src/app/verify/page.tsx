"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Bot, CheckCircle2, AlertCircle, Loader2 } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

function VerifyEmailContent() {
  const searchParams = useSearchParams();
  const token = searchParams.get("token");

  const [status, setStatus] = useState<"loading" | "success" | "error">("loading");
  const [message, setMessage] = useState<string>("Verifying your email address...");

  useEffect(() => {
    if (!token) {
      setStatus("error");
      setMessage("Verification link is missing a token.");
      return;
    }

    let active = true;
    async function verify() {
      try {
        const res = await fetch(`/api/backend/auth/verify/${encodeURIComponent(token!)}`, {
          method: "GET",
          cache: "no-store",
        });
        const data = await res.json().catch(() => null);
        if (!active) return;

        if (!res.ok) {
          setStatus("error");
          setMessage(data?.detail || data?.message || "This verification link is invalid or has already been used.");
          return;
        }

        setStatus("success");
        setMessage(data?.message || "Your email has been verified! You can now sign in.");
      } catch {
        if (!active) return;
        setStatus("error");
        setMessage("Unable to reach the server. Please try again shortly.");
      }
    }

    verify();
    return () => {
      active = false;
    };
  }, [token]);

  return (
    <div className="min-h-screen w-full flex items-center justify-center bg-background p-4">
      <Card className="w-full max-w-md border-border/80 shadow-lg">
        <CardHeader className="text-center space-y-3 pb-3">
          <div className="mx-auto p-3 rounded-2xl bg-primary/10 text-primary border border-primary/20 w-fit">
            <Bot className="w-7 h-7" />
          </div>
          <CardTitle className="text-lg font-bold">
            E-Commerce Support Copilot
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-5 text-center">
          {status === "loading" && (
            <div className="flex flex-col items-center gap-3 py-4 text-sm text-muted-foreground">
              <Loader2 className="w-7 h-7 animate-spin text-primary" />
              <p>{message}</p>
            </div>
          )}

          {status === "success" && (
            <div className="flex flex-col items-center gap-3 py-2">
              <CheckCircle2 className="w-10 h-10 text-emerald-600" />
              <p className="text-sm font-medium text-foreground">{message}</p>
              <Link href="/" className="w-full pt-2">
                <Button className="w-full">Go to Sign In</Button>
              </Link>
            </div>
          )}

          {status === "error" && (
            <div className="flex flex-col items-center gap-3 py-2">
              <AlertCircle className="w-10 h-10 text-destructive" />
              <p className="text-sm text-destructive font-medium">{message}</p>
              <Link href="/" className="w-full pt-2">
                <Button variant="outline" className="w-full">
                  Back to Sign In
                </Button>
              </Link>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

export default function VerifyEmailPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen w-full flex items-center justify-center bg-background">
          <Loader2 className="w-7 h-7 animate-spin text-primary" />
        </div>
      }
    >
      <VerifyEmailContent />
    </Suspense>
  );
}
