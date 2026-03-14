import { Suspense } from 'react';
import AuthScreen from '@/components/AuthScreen';

export default function AuthPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen flex items-center justify-center bg-gray-50">
          <div className="animate-spin w-10 h-10 border-4 border-seva-500 border-t-transparent rounded-full" />
        </div>
      }
    >
      <AuthScreen />
    </Suspense>
  );
}
