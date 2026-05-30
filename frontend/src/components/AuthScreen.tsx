'use client';

import Image from 'next/image';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { useState } from 'react';
import { useAuth } from '@/components/AuthProvider';
import { useTranslation } from '@/lib/i18n';

export default function AuthScreen() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const nextPath = searchParams.get('next') || '/dashboard';
  const { signIn, signUp, configured } = useAuth();
  const { t } = useTranslation();
  const [mode, setMode] = useState<'signin' | 'signup'>('signin');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError('');
    setMessage('');
    setSubmitting(true);

    const result = mode === 'signin'
      ? await signIn(email, password)
      : await signUp(email, password);

    setSubmitting(false);

    if (result.error) {
      setError(result.error);
      return;
    }

    if ('message' in result && typeof result.message === 'string' && result.message) {
      setMessage(result.message);
      return;
    }

    router.replace(nextPath);
  }

  return (
    <div className="min-h-screen bg-gradient-to-b from-seva-50 to-white flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-white rounded-2xl border shadow-sm p-6 space-y-5">
        <div className="text-center">
          <Image src="/icons/logo-namaste.png" alt="Sahaayak Seva" width={48} height={48} className="rounded-xl mx-auto mb-2" />
          <h1 className="text-2xl font-bold text-gray-900">{t('auth.title')}</h1>
          <p className="text-sm text-gray-500 mt-1">{t('auth.subtitle')}</p>
        </div>

        {!configured && (
          <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
            {t('auth.supabase_warning')}
          </div>
        )}

        <div className="flex rounded-xl bg-gray-100 p-1">
          <button
            onClick={() => setMode('signin')}
            className={`flex-1 rounded-lg px-3 py-2 text-sm font-medium ${mode === 'signin' ? 'bg-white shadow text-seva-700' : 'text-gray-500'}`}
          >
            {t('auth.sign_in')}
          </button>
          <button
            onClick={() => setMode('signup')}
            className={`flex-1 rounded-lg px-3 py-2 text-sm font-medium ${mode === 'signup' ? 'bg-white shadow text-seva-700' : 'text-gray-500'}`}
          >
            {t('auth.create_account')}
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3">
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder={t('auth.email_placeholder')}
            className="w-full border rounded-xl px-4 py-3 text-sm"
          />
          <input
            type="password"
            required
            minLength={6}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder={t('auth.password_placeholder')}
            className="w-full border rounded-xl px-4 py-3 text-sm"
          />
          {error && <p className="text-sm text-red-600">{error}</p>}
          {message && <p className="text-sm text-green-600">{message}</p>}
          <button
            type="submit"
            disabled={submitting || !configured}
            className="w-full rounded-xl bg-seva-600 text-white py-3 text-sm font-semibold hover:bg-seva-700 disabled:opacity-60"
          >
            {submitting ? t('auth.please_wait') : mode === 'signin' ? t('auth.sign_in') : t('auth.create_account')}
          </button>
        </form>

        <div className="text-center text-sm text-gray-500">
          <Link href="/" className="text-seva-700 hover:underline">{t('auth.back_to_landing')}</Link>
        </div>
      </div>
    </div>
  );
}


