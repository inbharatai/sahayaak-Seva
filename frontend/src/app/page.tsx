'use client';

import Image from 'next/image';
import Link from 'next/link';
import { Manrope, Playfair_Display } from 'next/font/google';
import {
  ArrowRight,
  AudioLines,
  BadgeCheck,
  Bell,
  BellRing,
  CalendarCheck,
  FileScan,
  Globe,
  HeartHandshake,
  Languages,
  Mail,
  MapPinned,
  Mic,
  ShieldCheck,
  Smartphone,
  Sparkles,
  Star,
  Stethoscope,
  Users,
  Zap,
} from 'lucide-react';
import { useTranslation } from '@/lib/i18n';
import { useInView } from '@/hooks/useInView';
import { DeviceMockup, FieldWorkIllustration } from '@/components/Illustrations';
import LanguageSelector from '@/components/LanguageSelector';

const headingFont = Playfair_Display({
  subsets: ['latin'],
  weight: ['600', '700', '800'],
});

const bodyFont = Manrope({
  subsets: ['latin'],
  weight: ['400', '500', '600', '700', '800'],
});

const trustStats = [
  { valueKey: 'trust_languages_value', labelKey: 'trust_languages_label' },
  { valueKey: 'trust_mobile_value', labelKey: 'trust_mobile_label' },
  { valueKey: 'trust_workflows_value', labelKey: 'trust_workflows_label' },
];

const highlights = [
  { titleKey: 'pill_voice', icon: AudioLines },
  { titleKey: 'pill_gov', icon: ShieldCheck },
  { titleKey: 'pill_mobile', icon: Smartphone },
  { titleKey: 'pill_multilingual', icon: Languages },
];

const featureCards = [
  {
    titleKey: 'feature_ai_title',
    descKey: 'feature_ai_desc',
    icon: Sparkles,
    accent: 'from-[#ffedd5] via-white to-[#fff7ed]',
    ring: 'ring-[#f59e0b]/20',
    iconColor: 'text-[#ea580c]',
  },
  {
    titleKey: 'feature_growth_title',
    descKey: 'feature_growth_desc',
    icon: Stethoscope,
    accent: 'from-[#dcfce7] via-white to-[#f0fdf4]',
    ring: 'ring-[#16a34a]/20',
    iconColor: 'text-[#15803d]',
  },
  {
    titleKey: 'feature_docs_title',
    descKey: 'feature_docs_desc',
    icon: FileScan,
    accent: 'from-[#dbeafe] via-white to-[#eff6ff]',
    ring: 'ring-[#2563eb]/20',
    iconColor: 'text-[#1d4ed8]',
  },
  {
    titleKey: 'feature_media_title',
    descKey: 'feature_media_desc',
    icon: ShieldCheck,
    accent: 'from-[#ede9fe] via-white to-[#faf5ff]',
    ring: 'ring-[#7c3aed]/20',
    iconColor: 'text-[#6d28d9]',
  },
  {
    titleKey: 'feature_reminders_title',
    descKey: 'feature_reminders_desc',
    icon: BellRing,
    accent: 'from-[#ecfccb] via-white to-[#f7fee7]',
    ring: 'ring-[#65a30d]/20',
    iconColor: 'text-[#4d7c0f]',
  },
  {
    titleKey: 'feature_scheme_title',
    descKey: 'feature_scheme_desc',
    icon: Zap,
    accent: 'from-[#ede9fe] via-white to-[#f5f3ff]',
    ring: 'ring-[#4338ca]/20',
    iconColor: 'text-[#3730a3]',
  },
  {
    titleKey: 'feature_email_title',
    descKey: 'feature_email_desc',
    icon: Mail,
    accent: 'from-[#fce7f3] via-white to-[#fdf2f8]',
    ring: 'ring-[#db2777]/20',
    iconColor: 'text-[#be185d]',
  },
  {
    titleKey: 'feature_calendar_title',
    descKey: 'feature_calendar_desc',
    icon: CalendarCheck,
    accent: 'from-[#e0f2fe] via-white to-[#f0f9ff]',
    ring: 'ring-[#0284c7]/20',
    iconColor: 'text-[#0369a1]',
  },
  {
    titleKey: 'feature_notify_title',
    descKey: 'feature_notify_desc',
    icon: Bell,
    accent: 'from-[#fef9c3] via-white to-[#fefce8]',
    ring: 'ring-[#ca8a04]/20',
    iconColor: 'text-[#a16207]',
  },
  {
    titleKey: 'feature_field_title',
    descKey: 'feature_field_desc',
    icon: HeartHandshake,
    accent: 'from-[#fee2e2] via-white to-[#fff1f2]',
    ring: 'ring-[#dc2626]/20',
    iconColor: 'text-[#be123c]',
  },
];

const impactStats = [
  { valueKey: 'impact_workers_value', labelKey: 'impact_workers_label', icon: Users },
  { valueKey: 'impact_languages_value', labelKey: 'impact_languages_label', icon: Languages },
  { valueKey: 'impact_features_value', labelKey: 'impact_features_label', icon: Sparkles },
  { valueKey: 'impact_rating_value', labelKey: 'impact_rating_label', icon: Star },
];

const workflow = [
  { step: '01', titleKey: 'workflow_1_title', descKey: 'workflow_1_desc' },
  { step: '02', titleKey: 'workflow_2_title', descKey: 'workflow_2_desc' },
  { step: '03', titleKey: 'workflow_3_title', descKey: 'workflow_3_desc' },
];

const promises = [
  'promise_1',
  'promise_2',
  'promise_3',
  'promise_4',
];

const mediaVaultWorkflow = [
  {
    titleKey: 'media_vault_flow_card_1_title',
    descKey: 'media_vault_flow_card_1_desc',
    badgeKey: 'media_vault_flow_card_1_badge',
    icon: FileScan,
    cardClass: 'border-sky-200/50 bg-sky-50/10',
    iconClass: 'bg-sky-100/15 text-sky-200',
    badgeClass: 'bg-sky-100/15 text-sky-100',
  },
  {
    titleKey: 'media_vault_flow_card_2_title',
    descKey: 'media_vault_flow_card_2_desc',
    badgeKey: 'media_vault_flow_card_2_badge',
    icon: ShieldCheck,
    cardClass: 'border-emerald-200/50 bg-emerald-50/10',
    iconClass: 'bg-emerald-100/15 text-emerald-200',
    badgeClass: 'bg-emerald-100/15 text-emerald-100',
  },
  {
    titleKey: 'media_vault_flow_card_3_title',
    descKey: 'media_vault_flow_card_3_desc',
    badgeKey: 'media_vault_flow_card_3_badge',
    icon: BadgeCheck,
    cardClass: 'border-amber-200/50 bg-amber-50/10',
    iconClass: 'bg-amber-100/15 text-amber-100',
    badgeClass: 'bg-amber-100/15 text-amber-50',
  },
];

const scannerSuiteCards = [
  {
    titleKey: 'scanner_suite_card_1_title',
    descKey: 'scanner_suite_card_1_desc',
    icon: FileScan,
    tone: 'border-sky-200 bg-sky-50/70 text-sky-800',
  },
  {
    titleKey: 'scanner_suite_card_2_title',
    descKey: 'scanner_suite_card_2_desc',
    icon: Stethoscope,
    tone: 'border-emerald-200 bg-emerald-50/70 text-emerald-800',
  },
  {
    titleKey: 'scanner_suite_card_3_title',
    descKey: 'scanner_suite_card_3_desc',
    icon: ShieldCheck,
    tone: 'border-amber-200 bg-amber-50/70 text-amber-800',
  },
  {
    titleKey: 'scanner_suite_card_4_title',
    descKey: 'scanner_suite_card_4_desc',
    icon: Globe,
    tone: 'border-violet-200 bg-violet-50/70 text-violet-800',
  },
];

export default function Home() {
  const { t } = useTranslation();
  const { ref: featuresRef, isInView: featuresInView } = useInView({ once: true, threshold: 0.1 });
  const { ref: workflowRef, isInView: workflowInView } = useInView({ once: true, threshold: 0.1 });
  const { ref: storyRef, isInView: storyInView } = useInView({ once: true, threshold: 0.1 });
  const { ref: mobileRef, isInView: mobileInView } = useInView({ once: true, threshold: 0.1 });
  const { ref: ctaRef, isInView: ctaInView } = useInView({ once: true, threshold: 0.1 });
  const { ref: impactRef, isInView: impactInView } = useInView({ once: true, threshold: 0.1 });
  const { ref: emailRef, isInView: emailInView } = useInView({ once: true, threshold: 0.1 });
  const { ref: techRef, isInView: techInView } = useInView({ once: true, threshold: 0.1 });

  return (
    <div className={`${bodyFont.className} landing-shell min-h-screen overflow-hidden bg-[#fffaf3] text-slate-900`}>
      <div className="tricolor-mesh pointer-events-none absolute inset-0 opacity-90" />
      <div className="pointer-events-none absolute inset-x-0 top-0 h-[520px] bg-[radial-gradient(circle_at_top,rgba(255,153,51,0.18),transparent_40%),radial-gradient(circle_at_85%_15%,rgba(6,78,59,0.16),transparent_26%),radial-gradient(circle_at_50%_55%,rgba(30,64,175,0.10),transparent_32%)]" />

      <div className="relative mx-auto max-w-7xl px-4 pb-16 pt-4 sm:px-6 lg:px-8 lg:pb-24">
        <header className="mb-8 rounded-full border border-white/70 bg-white/75 px-4 py-3 shadow-[0_16px_60px_rgba(15,23,42,0.08)] backdrop-blur md:mb-14 md:px-6 animate-fade-in-down">
          <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
            <div className="flex items-center gap-3">
              <Image src="/icons/logo-namaste.png" alt="Sahaayak Seva" width={44} height={44} className="rounded-lg shrink-0" />
              <div>
                <div className="text-xs font-semibold uppercase tracking-[0.28em] text-[#ea580c]">{t('landing.brand_kicker')}</div>
                <div className={`${headingFont.className} text-xl font-bold text-slate-900`}>{t('landing.hero_title')}</div>
              </div>
            </div>

            <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
              <div className="hidden sm:flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-700">
                <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
                {t('landing.demo_mode')}
              </div>
              <div className="rounded-full border border-slate-200 bg-white/90 px-2 py-1">
                <LanguageSelector />
              </div>
              <Link
                href="/dashboard"
                className="inline-flex items-center justify-center gap-1.5 rounded-full bg-slate-950 px-5 py-3 text-sm font-semibold text-white transition hover:bg-slate-800"
              >
                {t('landing.open_app')}
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>
        </header>

        <section className="relative grid gap-10 lg:grid-cols-[1.1fr_0.9fr] lg:items-center lg:gap-12">
          <div className="max-w-3xl">
            <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-orange-200 bg-white/80 px-4 py-2 text-xs font-semibold uppercase tracking-[0.22em] text-[#b45309] shadow-sm backdrop-blur animate-fade-in-down">
              <BadgeCheck className="h-4 w-4" />
              {t('landing.hero_badge')}
            </div>

            <h1 className={`${headingFont.className} max-w-4xl text-5xl font-semibold leading-[0.95] tracking-tight sm:text-6xl lg:text-7xl animate-fade-in-up bg-gradient-to-br from-slate-950 via-slate-800 to-[#b45309] bg-clip-text text-transparent`}>
              {t('landing.hero_headline')}
            </h1>

            <p className="mt-6 max-w-2xl text-lg leading-8 text-slate-600 sm:text-xl animate-fade-in-up" style={{ animationDelay: '0.1s' }}>
              {t('landing.hero_desc')}
            </p>

            <div className="mt-8 flex flex-col gap-3 sm:flex-row animate-fade-in-up" style={{ animationDelay: '0.2s' }}>
              <Link
                href="/dashboard"
                className="inline-flex items-center justify-center gap-2 rounded-full bg-[linear-gradient(135deg,#ff9933_0%,#ea580c_55%,#138808_100%)] px-7 py-4 text-base font-semibold text-white shadow-[0_24px_70px_rgba(234,88,12,0.28)] transition hover:translate-y-[-1px]"
              >
                {t('landing.get_started')}
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                href="/dashboard"
                className="inline-flex items-center justify-center gap-1.5 rounded-full border border-slate-200 bg-white/85 px-7 py-4 text-base font-semibold text-slate-900 shadow-sm transition hover:border-slate-300 hover:bg-white"
              >
                <span className="h-2.5 w-2.5 rounded-full bg-emerald-500 animate-pulse" />
                {t('landing.try_without_login')}
              </Link>
            </div>

            <div className="mt-8 flex flex-wrap gap-3 animate-fade-in-up" style={{ animationDelay: '0.3s' }}>
              {highlights.map(({ titleKey, icon: Icon }) => (
                <div
                  key={titleKey}
                  className="inline-flex items-center gap-2 rounded-full border border-white/80 bg-white/80 px-4 py-2 text-sm font-medium text-slate-700 shadow-sm backdrop-blur"
                >
                  <Icon className="h-4 w-4 text-[#0f766e]" />
                  {t(`landing.${titleKey}`)}
                </div>
              ))}
            </div>

            <div className="mt-10 grid grid-cols-2 gap-4 sm:grid-cols-4 animate-fade-in-up" style={{ animationDelay: '0.4s' }}>
              {trustStats.map((item) => (
                <div key={item.valueKey} className="rounded-3xl border border-white/90 bg-white/85 p-4 shadow-[0_18px_40px_rgba(15,23,42,0.07)] backdrop-blur">
                  <div className="text-2xl font-extrabold text-slate-950 sm:text-3xl">{t(`landing.${item.valueKey}`)}</div>
                  <div className="mt-1 text-sm leading-5 text-slate-500">{t(`landing.${item.labelKey}`)}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="relative mx-auto w-full max-w-[540px] animate-fade-in-right" style={{ animationDelay: '0.2s' }}>
            <div className="absolute -left-6 top-12 h-24 w-24 rounded-full bg-[#ff9933]/30 blur-2xl" />
            <div className="absolute -right-6 top-32 h-28 w-28 rounded-full bg-[#138808]/25 blur-2xl" />
            <div className="absolute bottom-6 left-1/2 h-28 w-28 -translate-x-1/2 rounded-full bg-[#1d4ed8]/20 blur-2xl" />

            <div className="relative rounded-[2rem] border border-white/80 bg-[linear-gradient(180deg,rgba(255,255,255,0.95),rgba(255,255,255,0.75))] p-4 shadow-[0_30px_100px_rgba(15,23,42,0.16)] backdrop-blur-xl sm:p-5 overflow-hidden">
              <DeviceMockup />
            </div>
          </div>
        </section>

        <section className="mt-10 relative rounded-[1.8rem] p-[1.5px] shadow-[0_16px_50px_rgba(15,23,42,0.12)]" style={{ background: 'linear-gradient(135deg,#FF9933 0%,#4338CA 50%,#138808 100%)' }}>
          <div className="rounded-[1.7rem] bg-[#fffaf3] p-5 sm:p-6 flex gap-4 items-start">
            <div className="shrink-0 rounded-2xl bg-gradient-to-br from-indigo-100 to-purple-100 p-3 mt-0.5">
              <Sparkles className="h-5 w-5 text-indigo-600" />
            </div>
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 mb-1.5">
                <span className="inline-flex rounded-full bg-indigo-600 px-2.5 py-0.5 text-[10px] font-bold text-white uppercase tracking-wider">{t('common.new')}</span>
                <h3 className="text-base font-bold text-slate-900 sm:text-lg">{t('landing.screening_strip_title')}</h3>
              </div>
              <p className="text-sm leading-5 text-slate-500">{t('landing.screening_strip_desc')}</p>
              <div className="mt-3 flex flex-wrap gap-2">
                <span className="rounded-full bg-blue-50 px-2.5 py-1 text-xs font-semibold text-blue-700">{t('landing.screening_chip_1')}</span>
                <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700">{t('landing.screening_chip_2')}</span>
                <span className="rounded-full bg-red-50 px-2.5 py-1 text-xs font-semibold text-red-700">{t('landing.screening_chip_3')}</span>
              </div>
            </div>
          </div>
        </section>

        <section className="mt-6 grid gap-4 lg:grid-cols-[1.08fr_0.92fr]">
          <div className="rounded-[2rem] border border-slate-200/80 bg-white/85 p-6 shadow-[0_20px_60px_rgba(15,23,42,0.08)] backdrop-blur">
            <div className="inline-flex items-center gap-2 rounded-full border border-violet-200 bg-violet-50 px-3 py-1.5 text-[11px] font-bold uppercase tracking-[0.22em] text-violet-700">
              <ShieldCheck className="h-4 w-4" />
              {t('common.new')}
            </div>
            <h3 className={`${headingFont.className} mt-4 text-2xl font-semibold tracking-tight text-slate-950 sm:text-3xl`}>
              {t('landing.media_vault_title')}
            </h3>
            <p className="mt-3 max-w-2xl text-sm leading-7 text-slate-600 sm:text-base">
              {t('landing.media_vault_desc')}
            </p>
            <div className="mt-5 flex flex-wrap gap-2">
              <span className="rounded-full bg-violet-50 px-3 py-1.5 text-xs font-semibold text-violet-700">{t('landing.media_vault_chip_1')}</span>
              <span className="rounded-full bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-700">{t('landing.media_vault_chip_2')}</span>
              <span className="rounded-full bg-sky-50 px-3 py-1.5 text-xs font-semibold text-sky-700">{t('landing.media_vault_chip_3')}</span>
            </div>

            <div className="mt-6 overflow-hidden rounded-[1.75rem] border border-slate-900/10 bg-slate-950 text-white shadow-[0_24px_70px_rgba(15,23,42,0.14)]">
              <div className="border-b border-white/10 px-5 py-4 sm:px-6">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <div className="text-[10px] font-bold uppercase tracking-[0.24em] text-orange-300">{t('landing.media_vault_flow_kicker')}</div>
                    <div className="mt-1 text-lg font-semibold tracking-tight text-white">{t('landing.media_vault_flow_title')}</div>
                  </div>
                  <span className="inline-flex rounded-full border border-emerald-300/25 bg-emerald-400/10 px-3 py-1 text-[11px] font-semibold text-emerald-200">
                    {t('landing.media_vault_flow_status')}
                  </span>
                </div>
              </div>

              <div className="grid gap-3 p-5 sm:grid-cols-3 sm:p-6">
                {mediaVaultWorkflow.map(({ titleKey, descKey, badgeKey, icon: Icon, cardClass, iconClass, badgeClass }) => (
                  <div key={titleKey} className={`rounded-2xl border px-4 py-4 ${cardClass}`}>
                    <div className="flex items-start justify-between gap-3">
                      <div className={`inline-flex rounded-2xl p-2.5 ${iconClass}`}>
                        <Icon className="h-4 w-4" />
                      </div>
                      <span className={`rounded-full px-2.5 py-1 text-[10px] font-bold uppercase tracking-[0.18em] ${badgeClass}`}>
                        {t(`landing.${badgeKey}`)}
                      </span>
                    </div>
                    <div className="mt-4 text-sm font-semibold text-white">{t(`landing.${titleKey}`)}</div>
                    <p className="mt-2 text-xs leading-6 text-white/70">{t(`landing.${descKey}`)}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="rounded-[2rem] bg-slate-950 p-6 text-white shadow-[0_24px_70px_rgba(15,23,42,0.16)]">
            <div className="text-xs font-semibold uppercase tracking-[0.24em] text-orange-300">{t('landing.media_vault_guardrails_title')}</div>
            <div className="mt-4 grid gap-3">
              <div className="rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm text-white/85">{t('landing.media_vault_note_1')}</div>
              <div className="rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm text-white/85">{t('landing.media_vault_note_2')}</div>
              <div className="rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm text-white/85">{t('landing.media_vault_note_3')}</div>
              <div className="rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm text-white/85">{t('landing.media_vault_note_4')}</div>
            </div>
          </div>
        </section>

        <section className="mt-12 rounded-[2rem] border border-slate-200/80 bg-[linear-gradient(135deg,#f8fafc_0%,#ffffff_40%,#f0f9ff_100%)] p-6 shadow-[0_24px_70px_rgba(15,23,42,0.08)] sm:p-8">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <div className="max-w-3xl">
              <div className="inline-flex items-center gap-2 rounded-full border border-sky-200 bg-sky-50 px-3 py-1.5 text-[11px] font-bold uppercase tracking-[0.22em] text-sky-700">
                <FileScan className="h-4 w-4" />
                {t('landing.scanner_suite_kicker')}
              </div>
              <h2 className={`${headingFont.className} mt-4 text-3xl font-semibold tracking-tight text-slate-950 sm:text-4xl`}>
                {t('landing.scanner_suite_title')}
              </h2>
              <p className="mt-4 text-base leading-7 text-slate-600 sm:text-lg">
                {t('landing.scanner_suite_desc')}
              </p>
            </div>
            <div className="flex flex-wrap gap-2 lg:max-w-xl lg:justify-end">
              <span className="rounded-full bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-700">{t('landing.scanner_suite_chip_1')}</span>
              <span className="rounded-full bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-700">{t('landing.scanner_suite_chip_2')}</span>
              <span className="rounded-full bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-700">{t('landing.scanner_suite_chip_3')}</span>
              <span className="rounded-full bg-violet-50 px-3 py-1.5 text-xs font-semibold text-violet-700">{t('landing.scanner_suite_chip_4')}</span>
            </div>
          </div>

          <div className="mt-6 grid gap-4 sm:grid-cols-2">
            {scannerSuiteCards.map(({ titleKey, descKey, icon: Icon, tone }) => (
              <article key={titleKey} className={`rounded-2xl border p-5 shadow-sm ${tone}`}>
                <div className="inline-flex rounded-2xl bg-white/85 p-2.5">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 text-lg font-extrabold tracking-tight text-slate-950">{t(`landing.${titleKey}`)}</h3>
                <p className="mt-2 text-sm leading-6 text-slate-700">{t(`landing.${descKey}`)}</p>
              </article>
            ))}
          </div>
        </section>

        {/* ─── Voice-to-Form Showcase ─── */}
        <section className="mt-16 relative">
          <div className="rounded-[2.25rem] border border-emerald-200/60 bg-[linear-gradient(135deg,#f0fdf4_0%,#ffffff_40%,#eff6ff_100%)] p-8 shadow-[0_24px_70px_rgba(22,163,74,0.08)] overflow-hidden">
            <div className="absolute -right-12 -top-12 h-40 w-40 rounded-full bg-emerald-200/30 blur-3xl" />
            <div className="absolute -left-8 bottom-0 h-32 w-32 rounded-full bg-blue-200/20 blur-3xl" />

            <div className="relative grid gap-8 lg:grid-cols-2 lg:items-center">
              <div>
                <div className="inline-flex items-center gap-2 rounded-full border border-emerald-200 bg-white px-4 py-2 text-xs font-bold uppercase tracking-[0.22em] text-emerald-700 shadow-sm mb-4">
                  <Mic className="h-4 w-4" />
                  {t('common.new')}
                </div>
                <h2 className={`${headingFont.className} text-3xl font-semibold tracking-tight text-slate-950 sm:text-4xl`}>
                  {t('landing.voiceform_title')}
                </h2>
                <p className="mt-4 text-base leading-7 text-slate-600 sm:text-lg">
                  {t('landing.voiceform_desc')}
                </p>
                <div className="mt-6 flex flex-wrap gap-2">
                  <span className="rounded-full bg-emerald-50 border border-emerald-200 px-3 py-1.5 text-xs font-semibold text-emerald-700">{t('landing.voiceform_chip_1')}</span>
                  <span className="rounded-full bg-blue-50 border border-blue-200 px-3 py-1.5 text-xs font-semibold text-blue-700">{t('landing.voiceform_chip_2')}</span>
                  <span className="rounded-full bg-amber-50 border border-amber-200 px-3 py-1.5 text-xs font-semibold text-amber-700">{t('landing.voiceform_chip_3')}</span>
                  <span className="rounded-full bg-purple-50 border border-purple-200 px-3 py-1.5 text-xs font-semibold text-purple-700">{t('landing.voiceform_chip_4')}</span>
                </div>
              </div>

              {/* Mini voice-form mockup */}
              <div className="relative mx-auto w-full max-w-sm">
                <div className="rounded-2xl border border-slate-200/80 bg-white shadow-[0_20px_60px_rgba(15,23,42,0.12)] overflow-hidden">
                  <div className="bg-slate-950 px-4 py-3 flex items-center gap-2">
                    <Mic className="h-4 w-4 text-emerald-400" />
                    <span className="text-sm font-semibold text-white">{t('landing.voiceform_mock_header')}</span>
                    <span className="ml-auto h-2 w-2 rounded-full bg-red-500 animate-pulse" />
                  </div>
                  <div className="p-3 space-y-2">
                    <div className="rounded-xl bg-red-50 border border-red-100 p-3">
                      <div className="flex items-center gap-2">
                        <div className="h-3 w-3 rounded-full bg-red-500 animate-pulse" />
                        <span className="text-xs font-semibold text-red-700">{t('landing.voiceform_mock_recording')}</span>
                      </div>
                      <p className="mt-1.5 text-[11px] text-slate-600 italic">&ldquo;{t('landing.voiceform_mock_transcript')}&rdquo;</p>
                    </div>
                    <div className="rounded-xl bg-emerald-50 border border-emerald-100 p-3 space-y-1.5">
                      <div className="flex items-center gap-1.5 mb-1">
                        <Sparkles className="h-3 w-3 text-emerald-600" />
                        <span className="text-[10px] font-bold text-emerald-700 uppercase tracking-wider">{t('landing.voiceform_mock_filled')}</span>
                      </div>
                      <div className="grid grid-cols-2 gap-1.5 text-[11px]">
                        <div className="rounded-lg bg-white px-2 py-1.5 border border-emerald-200"><span className="text-slate-400">Name:</span> <span className="font-semibold text-slate-900">Rahim Sheikh</span></div>
                        <div className="rounded-lg bg-white px-2 py-1.5 border border-emerald-200"><span className="text-slate-400">Age:</span> <span className="font-semibold text-slate-900">45</span></div>
                        <div className="rounded-lg bg-white px-2 py-1.5 border border-emerald-200"><span className="text-slate-400">Gender:</span> <span className="font-semibold text-slate-900">Male</span></div>
                        <div className="rounded-lg bg-white px-2 py-1.5 border border-emerald-200"><span className="text-slate-400">BP:</span> <span className="font-semibold text-slate-900">130/85</span></div>
                      </div>
                    </div>
                    <div className="rounded-xl bg-blue-50 p-3 flex items-center gap-2">
                      <MapPinned className="h-4 w-4 text-blue-600 shrink-0" />
                      <span className="text-xs font-medium text-blue-700">{t('landing.voiceform_mock_gps')}</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ─── Calendar + Notifications Showcase ─── */}
        <section className="mt-16 relative">
          <div className="rounded-[2.25rem] border border-sky-200/60 bg-[linear-gradient(135deg,#f0f9ff_0%,#ffffff_40%,#fefce8_100%)] p-8 shadow-[0_24px_70px_rgba(2,132,199,0.08)] overflow-hidden">
            <div className="absolute -right-12 -top-12 h-40 w-40 rounded-full bg-sky-200/30 blur-3xl" />
            <div className="absolute -left-8 bottom-0 h-32 w-32 rounded-full bg-amber-200/20 blur-3xl" />

            <div className="relative grid gap-8 lg:grid-cols-2 lg:items-center">
              <div>
                <div className="inline-flex items-center gap-2 rounded-full border border-sky-200 bg-white px-4 py-2 text-xs font-bold uppercase tracking-[0.22em] text-[#0369a1] shadow-sm mb-4">
                  <CalendarCheck className="h-4 w-4" />
                  {t('common.new')}
                </div>
                <h2 className={`${headingFont.className} text-3xl font-semibold tracking-tight text-slate-950 sm:text-4xl`}>
                  {t('landing.calendar_title')}
                </h2>
                <p className="mt-4 text-base leading-7 text-slate-600 sm:text-lg">
                  {t('landing.calendar_desc')}
                </p>
                <div className="mt-6 flex flex-wrap gap-2">
                  <span className="rounded-full bg-sky-50 border border-sky-200 px-3 py-1.5 text-xs font-semibold text-sky-700">{t('landing.calendar_chip_1')}</span>
                  <span className="rounded-full bg-amber-50 border border-amber-200 px-3 py-1.5 text-xs font-semibold text-amber-700">{t('landing.calendar_chip_2')}</span>
                  <span className="rounded-full bg-emerald-50 border border-emerald-200 px-3 py-1.5 text-xs font-semibold text-emerald-700">{t('landing.calendar_chip_3')}</span>
                  <span className="rounded-full bg-purple-50 border border-purple-200 px-3 py-1.5 text-xs font-semibold text-purple-700">{t('landing.calendar_chip_4')}</span>
                </div>
              </div>

              {/* Mini calendar + notification UI mockup */}
              <div className="relative mx-auto w-full max-w-sm">
                <div className="rounded-2xl border border-slate-200/80 bg-white shadow-[0_20px_60px_rgba(15,23,42,0.12)] overflow-hidden">
                  <div className="bg-slate-950 px-4 py-3 flex items-center gap-2">
                    <CalendarCheck className="h-4 w-4 text-sky-400" />
                    <span className="text-sm font-semibold text-white">{t('landing.calendar_mock_header')}</span>
                    <span className="ml-auto h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
                  </div>
                  <div className="p-3 space-y-2">
                    <div className="rounded-xl bg-sky-50 p-3">
                      <div className="flex items-center gap-2">
                        <div className="h-8 w-8 rounded-full bg-sky-100 flex items-center justify-center">
                          <CalendarCheck className="h-4 w-4 text-sky-700" />
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className="text-xs font-semibold text-slate-900 truncate">{t('landing.calendar_mock_gcal')}</div>
                          <div className="text-[10px] text-slate-500 truncate">{t('landing.calendar_mock_gcal_desc')}</div>
                        </div>
                      </div>
                    </div>
                    <div className="rounded-xl bg-amber-50 border border-amber-100 p-3">
                      <div className="flex items-center gap-1.5 mb-1.5">
                        <Mail className="h-3 w-3 text-amber-600" />
                        <span className="text-[10px] font-bold text-amber-700 uppercase tracking-wider">{t('landing.calendar_mock_email_label')}</span>
                      </div>
                      <div className="text-xs text-amber-800 leading-relaxed">
                        &ldquo;{t('landing.calendar_mock_email_body')}&rdquo;
                      </div>
                    </div>
                    <div className="rounded-xl bg-emerald-50 p-3 flex items-center gap-2">
                      <Bell className="h-4 w-4 text-emerald-600 shrink-0" />
                      <span className="text-xs font-medium text-emerald-700">{t('landing.calendar_mock_push')}</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ─── Gmail + AI Email Showcase ─── */}
        <section ref={emailRef} className="mt-16 relative">
          <div className={`rounded-[2.25rem] border border-pink-200/60 bg-[linear-gradient(135deg,#fdf2f8_0%,#ffffff_40%,#eff6ff_100%)] p-8 shadow-[0_24px_70px_rgba(219,39,119,0.08)] overflow-hidden ${emailInView ? 'animate-fade-in-up' : 'opacity-0'}`}>
            <div className="absolute -right-12 -top-12 h-40 w-40 rounded-full bg-pink-200/30 blur-3xl" />
            <div className="absolute -left-8 bottom-0 h-32 w-32 rounded-full bg-blue-200/20 blur-3xl" />

            <div className="relative grid gap-8 lg:grid-cols-2 lg:items-center">
              <div>
                <div className="inline-flex items-center gap-2 rounded-full border border-pink-200 bg-white px-4 py-2 text-xs font-bold uppercase tracking-[0.22em] text-[#be185d] shadow-sm mb-4">
                  <Mail className="h-4 w-4" />
                  {t('common.new')}
                </div>
                <h2 className={`${headingFont.className} text-3xl font-semibold tracking-tight text-slate-950 sm:text-4xl`}>
                  {t('landing.email_title')}
                </h2>
                <p className="mt-4 text-base leading-7 text-slate-600 sm:text-lg">
                  {t('landing.email_desc')}
                </p>
                <div className="mt-6 flex flex-wrap gap-2">
                  <span className="rounded-full bg-pink-50 border border-pink-200 px-3 py-1.5 text-xs font-semibold text-pink-700">{t('landing.email_chip_1')}</span>
                  <span className="rounded-full bg-purple-50 border border-purple-200 px-3 py-1.5 text-xs font-semibold text-purple-700">{t('landing.email_chip_2')}</span>
                  <span className="rounded-full bg-blue-50 border border-blue-200 px-3 py-1.5 text-xs font-semibold text-blue-700">{t('landing.email_chip_3')}</span>
                  <span className="rounded-full bg-emerald-50 border border-emerald-200 px-3 py-1.5 text-xs font-semibold text-emerald-700">{t('landing.email_chip_4')}</span>
                </div>
              </div>

              {/* Mini email UI mockup */}
              <div className="relative mx-auto w-full max-w-sm">
                <div className="rounded-2xl border border-slate-200/80 bg-white shadow-[0_20px_60px_rgba(15,23,42,0.12)] overflow-hidden">
                  <div className="bg-slate-950 px-4 py-3 flex items-center gap-2">
                    <Mail className="h-4 w-4 text-pink-400" />
                    <span className="text-sm font-semibold text-white">{t('landing.email_mock_header')}</span>
                    <span className="ml-auto h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
                  </div>
                  <div className="p-3 space-y-2">
                    <div className="rounded-xl bg-slate-50 p-3">
                      <div className="flex items-center gap-2">
                        <div className="h-8 w-8 rounded-full bg-orange-100 flex items-center justify-center text-xs font-bold text-orange-700">DO</div>
                        <div className="flex-1 min-w-0">
                          <div className="text-xs font-semibold text-slate-900 truncate">{t('landing.email_mock_sender')}</div>
                          <div className="text-[10px] text-slate-500 truncate">{t('landing.email_mock_subject')}</div>
                        </div>
                      </div>
                    </div>
                    <div className="rounded-xl bg-purple-50 border border-purple-100 p-3">
                      <div className="flex items-center gap-1.5 mb-1.5">
                        <Sparkles className="h-3 w-3 text-purple-600" />
                        <span className="text-[10px] font-bold text-purple-700 uppercase tracking-wider">{t('landing.email_mock_ai_label')}</span>
                      </div>
                      <div className="text-xs text-purple-800 leading-relaxed">
                        &ldquo;{t('landing.email_mock_ai_prompt')}&rdquo;
                      </div>
                    </div>
                    <div className="rounded-xl bg-emerald-50 p-3 flex items-center gap-2">
                      <BadgeCheck className="h-4 w-4 text-emerald-600 shrink-0" />
                      <span className="text-xs font-medium text-emerald-700">{t('landing.email_mock_sent')}</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ─── Impact Stats Strip ─── */}
        <section ref={impactRef} className="mt-16">
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            {impactStats.map(({ valueKey, labelKey, icon: Icon }, idx) => (
              <div
                key={valueKey}
                className={`rounded-[1.75rem] border border-white/90 bg-white/85 p-6 text-center shadow-[0_18px_50px_rgba(15,23,42,0.06)] backdrop-blur ${impactInView ? 'stagger-item in-view' : 'stagger-item'}`}
                style={{ animationDelay: impactInView ? `${idx * 0.1}s` : '0s' }}
              >
                <Icon className="mx-auto h-6 w-6 text-[#ea580c] mb-3" />
                <div className="text-3xl font-extrabold text-slate-950 sm:text-4xl">{t(`landing.${valueKey}`)}</div>
                <div className="mt-2 text-sm leading-5 text-slate-500">{t(`landing.${labelKey}`)}</div>
              </div>
            ))}
          </div>
        </section>

        {/* ─── AI Speech & Language Section ─── */}
        <section ref={techRef} className="mt-16 relative">
          <div className={`rounded-[2.25rem] overflow-hidden border border-slate-200/80 shadow-[0_30px_90px_rgba(15,23,42,0.10)] ${techInView ? 'animate-fade-in-up' : 'opacity-0'}`}>
            {/* Header gradient bar */}
            <div className="relative bg-slate-950 px-6 py-8 sm:px-10 sm:py-10 overflow-hidden">
              <div className="absolute inset-0 opacity-20">
                <div className="absolute -left-10 -top-10 h-48 w-48 rounded-full bg-[#FF9933] blur-3xl" />
                <div className="absolute right-0 top-0 h-36 w-36 rounded-full bg-[#138808] blur-3xl" />
                <div className="absolute bottom-0 left-1/2 h-32 w-32 -translate-x-1/2 rounded-full bg-[#1d4ed8] blur-3xl" />
              </div>
              <div className="relative flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <div className="flex items-center gap-3 mb-3">
                    <div className="flex items-center gap-2 rounded-full bg-white/10 px-3 py-1.5 backdrop-blur">
                      <Zap className="h-4 w-4 text-[#FF9933]" />
                      <span className="text-xs font-bold uppercase tracking-[0.22em] text-white/90">{t('landing.tech_kicker')}</span>
                    </div>
                  </div>
                  <h2 className={`${headingFont.className} text-2xl font-semibold tracking-tight text-white sm:text-3xl lg:text-4xl`}>
                    {t('landing.tech_title')}
                  </h2>
                  <p className="mt-3 max-w-2xl text-base leading-7 text-white/70 sm:text-lg">{t('landing.tech_desc')}</p>
                </div>

              </div>
            </div>

            {/* Capability cards */}
            <div className="bg-gradient-to-b from-white to-[#fffaf3] p-6 sm:p-8">
              <div className="grid gap-4 sm:grid-cols-2">
                {/* STT Card */}
                <div className={`group rounded-[1.75rem] border border-blue-100 bg-gradient-to-br from-blue-50 via-white to-indigo-50/50 p-6 shadow-sm transition duration-300 hover:-translate-y-1 hover:shadow-lg ${techInView ? 'stagger-item in-view' : 'stagger-item'}`} style={{ animationDelay: techInView ? '0.1s' : '0s' }}>
                  <div className="mb-4 inline-flex rounded-2xl bg-blue-100 p-3">
                    <Mic className="h-6 w-6 text-blue-700" />
                  </div>
                  <div className="flex items-center gap-2 mb-2">
                    <h3 className="text-lg font-extrabold tracking-tight text-slate-950">{t('landing.tech_stt_title')}</h3>
                  </div>
                  <p className="text-sm leading-6 text-slate-600">{t('landing.tech_stt_desc')}</p>
                </div>

                {/* Translation Card */}
                <div className={`group rounded-[1.75rem] border border-purple-100 bg-gradient-to-br from-purple-50 via-white to-violet-50/50 p-6 shadow-sm transition duration-300 hover:-translate-y-1 hover:shadow-lg ${techInView ? 'stagger-item in-view' : 'stagger-item'}`} style={{ animationDelay: techInView ? '0.2s' : '0s' }}>
                  <div className="mb-4 inline-flex rounded-2xl bg-purple-100 p-3">
                    <Globe className="h-6 w-6 text-purple-700" />
                  </div>
                  <div className="flex items-center gap-2 mb-2">
                    <h3 className="text-lg font-extrabold tracking-tight text-slate-950">{t('landing.tech_translate_title')}</h3>
                  </div>
                  <p className="text-sm leading-6 text-slate-600">{t('landing.tech_translate_desc')}</p>
                </div>
              </div>

              {/* Language support strip */}
              <div className="mt-6 rounded-2xl bg-slate-50 border border-slate-100 p-4 sm:p-5">
                <div className="flex flex-wrap items-center gap-3">
                  <div className="flex items-center gap-2">
                    <Languages className="h-4 w-4 text-[#b45309]" />
                    <span className="text-xs font-bold uppercase tracking-[0.18em] text-slate-500">{t('landing.tech_languages_label')}</span>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {['Hindi', 'Bengali', 'English', 'Tamil', 'Telugu', 'Marathi', 'Gujarati', 'Kannada', 'Malayalam', 'Punjabi', 'Assamese', 'Odia'].map((lang) => (
                      <span key={lang} className="rounded-full bg-white border border-slate-200 px-2.5 py-1 text-[11px] font-semibold text-slate-700">{lang}</span>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section ref={storyRef} className="mt-16 grid gap-6 lg:grid-cols-[0.95fr_1.05fr] lg:items-center">
          <div className="rounded-[2rem] border border-slate-200/80 bg-white/80 p-8 shadow-[0_24px_70px_rgba(15,23,42,0.07)] backdrop-blur">
            <div className={`text-sm font-semibold uppercase tracking-[0.22em] text-[#b45309] ${storyInView ? 'animate-fade-in-left' : 'opacity-0'}`}>
              {t('landing.story_kicker')}
            </div>
            <h2 className={`${headingFont.className} mt-3 text-3xl font-semibold tracking-tight text-slate-950 sm:text-4xl ${storyInView ? 'animate-fade-in-up' : 'opacity-0'}`} style={{ animationDelay: storyInView ? '0.1s' : '0s' }}>
              {t('landing.story_title')}
            </h2>
            <p className={`mt-4 text-base leading-7 text-slate-600 sm:text-lg ${storyInView ? 'animate-fade-in-up' : 'opacity-0'}`} style={{ animationDelay: storyInView ? '0.2s' : '0s' }}>
              {t('landing.story_desc')}
            </p>

            <div className=" mt-6 grid gap-3">
              {promises.map((promiseKey, idx) => (
                <div
                  key={promiseKey}
                  className={`flex items-start gap-3 rounded-2xl bg-slate-50 px-4 py-3 ${storyInView ? 'stagger-item in-view' : 'stagger-item'}`}
                  style={{ animationDelay: storyInView ? `${0.3 + idx * 0.1}s` : '0s' }}
                >
                  <BadgeCheck className="mt-0.5 h-5 w-5 shrink-0 text-[#15803d]" />
                  <span className="text-sm leading-6 text-slate-700 sm:text-base">{t(`landing.${promiseKey}`)}</span>
                </div>
              ))}
            </div>
          </div>

          <div ref={featuresRef} className="grid gap-4 grid-cols-2 xl:grid-cols-3">
            {featureCards.map(({ titleKey, descKey, icon: Icon, accent, ring, iconColor }, idx) => (
              <article
                key={titleKey}
                className={`group rounded-[1.9rem] border border-white/80 bg-gradient-to-br ${accent} p-6 shadow-[0_18px_50px_rgba(15,23,42,0.08)] ring-1 ${ring} transition duration-300 hover:-translate-y-1 hover:shadow-[0_26px_70px_rgba(15,23,42,0.12)] ${featuresInView ? 'stagger-item in-view' : 'stagger-item'}`}
                style={{ animationDelay: featuresInView ? `${idx * 0.1}s` : '0s' }}
              >
                <div className={`mb-5 inline-flex rounded-2xl bg-white/90 p-3 shadow-sm ${iconColor}`}>
                  <Icon className="h-6 w-6" />
                </div>
                <h3 className="text-xl font-extrabold tracking-tight text-slate-950">{t(`landing.${titleKey}`)}</h3>
                <p className="mt-3 text-sm leading-6 text-slate-600">{t(`landing.${descKey}`)}</p>
              </article>
            ))}
          </div>
        </section>

        <section ref={workflowRef} className="mt-16 rounded-[2.25rem] border border-slate-200/80 bg-slate-950 px-6 py-8 text-white shadow-[0_30px_90px_rgba(15,23,42,0.18)] sm:px-8 sm:py-10 lg:px-10">
          <div className="grid gap-8 lg:grid-cols-[0.9fr_1.1fr] lg:items-center">
            <div>
              <div className={`text-sm font-semibold uppercase tracking-[0.24em] text-orange-300 ${workflowInView ? 'animate-fade-in-down' : 'opacity-0'}`}>
                {t('landing.workflow_kicker')}
              </div>
              <h2 className={`${headingFont.className} mt-3 text-3xl font-semibold tracking-tight text-white sm:text-4xl ${workflowInView ? 'animate-fade-in-up' : 'opacity-0'}`} style={{ animationDelay: workflowInView ? '0.1s' : '0s' }}>
                {t('landing.workflow_title')}
              </h2>
              <p className={`mt-4 max-w-xl text-base leading-7 text-white/70 sm:text-lg ${workflowInView ? 'animate-fade-in-up' : 'opacity-0'}`} style={{ animationDelay: workflowInView ? '0.2s' : '0s' }}>
                {t('landing.workflow_desc')}
              </p>
            </div>

            <div className="grid gap-4 md:grid-cols-3">
              {workflow.map((item, idx) => (
                <div
                  key={item.step}
                  className={`rounded-[1.75rem] border border-white/10 bg-white/5 p-5 backdrop-blur ${workflowInView ? 'stagger-item in-view' : 'stagger-item'}`}
                  style={{ animationDelay: workflowInView ? `${idx * 0.15}s` : '0s' }}
                >
                  <div className="text-sm font-semibold tracking-[0.24em] text-emerald-300">{item.step}</div>
                  <h3 className="mt-4 text-xl font-bold text-white">{t(`landing.${item.titleKey}`)}</h3>
                  <p className="mt-3 text-sm leading-6 text-white/70">{t(`landing.${item.descKey}`)}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section ref={mobileRef} className="mt-16 grid gap-6 lg:grid-cols-[1.05fr_0.95fr] lg:items-center">
          <div className={`rounded-[2rem] border border-[#bfdbfe] bg-[linear-gradient(180deg,#eff6ff_0%,#ffffff_100%)] p-8 shadow-[0_24px_70px_rgba(37,99,235,0.10)] ${mobileInView ? 'animate-fade-in-left' : 'opacity-0'}`}>
            <div className="inline-flex items-center gap-2 rounded-full border border-blue-200 bg-white px-4 py-2 text-xs font-semibold uppercase tracking-[0.2em] text-[#1d4ed8]">
              <Smartphone className="h-4 w-4" />
              {t('landing.mobile_kicker')}
            </div>
            <h2 className={`${headingFont.className} mt-4 text-3xl font-semibold tracking-tight text-slate-950 sm:text-4xl`}>
              {t('landing.mobile_title')}
            </h2>
            <p className="mt-4 max-w-xl text-base leading-7 text-slate-600 sm:text-lg">{t('landing.mobile_desc')}</p>

            <div className="mt-6 grid gap-4 sm:grid-cols-2">
              <div className="rounded-[1.5rem] bg-white p-5 shadow-sm">
                <div className="text-sm font-semibold uppercase tracking-[0.18em] text-[#0f766e]">{t('landing.mobile_card_1_label')}</div>
                <div className="mt-2 text-lg font-bold text-slate-950">{t('landing.mobile_card_1_title')}</div>
                <div className="mt-2 text-sm leading-6 text-slate-600">{t('landing.mobile_card_1_desc')}</div>
              </div>
              <div className="rounded-[1.5rem] bg-white p-5 shadow-sm">
                <div className="text-sm font-semibold uppercase tracking-[0.18em] text-[#ea580c]">{t('landing.mobile_card_2_label')}</div>
                <div className="mt-2 text-lg font-bold text-slate-950">{t('landing.mobile_card_2_title')}</div>
                <div className="mt-2 text-sm leading-6 text-slate-600">{t('landing.mobile_card_2_desc')}</div>
              </div>
            </div>
          </div>

          <div className={`rounded-[2rem] border border-orange-100 bg-[linear-gradient(135deg,#fff7ed_0%,#ffffff_35%,#f0fdf4_100%)] p-8 shadow-[0_24px_70px_rgba(234,88,12,0.08)] ${mobileInView ? 'animate-fade-in-right' : 'opacity-0'}`}>
            <div className="text-sm font-semibold uppercase tracking-[0.22em] text-[#b45309]">{t('landing.cta_kicker')}</div>
            <h2 className={`${headingFont.className} mt-3 text-3xl font-semibold tracking-tight text-slate-950 sm:text-4xl`}>
              {t('landing.cta_title')}
            </h2>
            <p className="mt-4 text-base leading-7 text-slate-600 sm:text-lg">{t('landing.cta_desc')}</p>

            <div className="mt-6 flex flex-col gap-3 sm:flex-row">
              <Link
                href="/dashboard"
                className="inline-flex items-center justify-center gap-2 rounded-full bg-slate-950 px-6 py-4 text-base font-semibold text-white transition hover:bg-slate-800"
              >
                {t('landing.cta_primary')}
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                href="/dashboard"
                className="inline-flex items-center justify-center gap-1.5 rounded-full border border-emerald-300 bg-emerald-50 px-6 py-4 text-base font-semibold text-emerald-800 transition hover:bg-emerald-100"
              >
                <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
                {t('landing.try_without_login')}
              </Link>
            </div>
          </div>
        </section>

        <footer className="mt-16 border-t border-slate-200/80 pt-8 pb-2">
          <div className="flex flex-col items-center gap-3">
            <div className="text-xs font-medium text-slate-500 sm:text-sm">{t('landing.footer')}</div>
            <div className="flex items-center gap-2 text-[11px] text-slate-400">
              <span>{t('landing.footer_speech')}</span>
            </div>
          </div>
        </footer>
      </div>
    </div>
  );
}


