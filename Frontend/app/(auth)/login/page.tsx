'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';
import { toast } from '@/components/toast';
import { useAuth } from '@/context/auth-context';

import { AuthForm } from '@/components/auth-form';
import { SubmitButton } from '@/components/submit-button';

export default function Page() {
  const router = useRouter();
  const { user, login, loading } = useAuth();

  const [email, setEmail] = useState('');
  const [isSuccessful, setIsSuccessful] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Redirect if already logged in
  useEffect(() => {
    if (!loading && user) {
      // User is already logged in, redirect to dashboard
      router.replace('/');
    }
  }, [user, loading, router]);

  const handleSubmit = async (formData: FormData) => {
    const emailValue = formData.get('email') as string;
    const password = formData.get('password') as string;

    if (!emailValue || !password) {
      toast({
        type: 'error',
        description: 'Please fill in all fields!',
      });
      return;
    }

    if (password.length < 6) {
      toast({
        type: 'error',
        description: 'Password must be at least 6 characters!',
      });
      return;
    }

    setEmail(emailValue);
    setIsSubmitting(true);

    try {
      await login(emailValue, password);
      setIsSuccessful(true);
      toast({
        type: 'success',
        description: 'Successfully signed in!',
      });
      router.push('/');
    } catch (error) {
      toast({
        type: 'error',
        description: error instanceof Error ? error.message : 'Invalid credentials!',
      });
      setIsSuccessful(false);
    } finally {
      setIsSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="flex h-dvh w-screen items-center justify-center bg-background">
        <div className="text-sm text-gray-500">Loading...</div>
      </div>
    );
  }

  return (
    <div className="flex h-dvh w-screen items-start pt-12 md:pt-0 md:items-center justify-center bg-background">
      <div className="w-full max-w-md overflow-hidden rounded-2xl flex flex-col gap-12">
        <div className="flex flex-col items-center justify-center gap-2 px-4 text-center sm:px-16">
          <h3 className="text-xl font-semibold dark:text-zinc-50">Sign In</h3>
          <p className="text-sm text-gray-500 dark:text-zinc-400">
            Use your email and password to sign in
          </p>
        </div>
        <AuthForm action={handleSubmit} defaultEmail={email}>
          <SubmitButton isSuccessful={isSuccessful} >
            {isSubmitting ? 'Signing in...' : 'Sign in'}
          </SubmitButton>
          <p className="text-center text-sm text-gray-600 mt-4 dark:text-zinc-400">
            {"Don't have an account? "}
            <Link
              href="/register"
              className="font-semibold text-gray-800 hover:underline dark:text-zinc-200"
            >
              Sign up
            </Link>
            {' for free.'}
          </p>
        </AuthForm>
      </div>
    </div>
  );
}
