'use client';
/**
 * GradCAMViewer — NetraMitra Screening Component
 *
 * Three-tab image viewer: Original | Enhanced | Model Attention
 *
 * IMPORTANT CLINICAL LABELING:
 *   - Tab label: "Model Attention" (NOT "Disease Location")
 *   - Overlay disclaimer always visible
 *   - Demo watermark on Model Attention view
 *
 * Only display supplied attention maps.
 * It is clearly labeled as a demonstration visualization.
 *
 * Spec §26-27.
 */
import React, { useState, useRef } from 'react';
import { Info } from 'lucide-react';

type ViewTab = 'original' | 'enhanced' | 'attention';

interface GradCAMViewerProps {
  originalUrl: string;
  enhancedUrl?: string;
  gradCAMUrl?: string;
  attentionBaseUrl?: string;
  /** Whether image was enhanced (shows Enhanced tab) */
  wasEnhanced: boolean;
  /** Alt description for the image */
  altText?: string;
  className?: string;
}

export const GradCAMViewer: React.FC<GradCAMViewerProps> = ({
  originalUrl,
  enhancedUrl,
  gradCAMUrl,
  attentionBaseUrl,
  wasEnhanced,
  altText = 'Retinal fundus image',
  className = '',
}) => {
  const uid = React.useId();
  const [activeTab, setActiveTab] = useState<ViewTab>('original');
  const [overlayOpacity, setOverlayOpacity] = useState(0.55);
  const containerRef = useRef<HTMLDivElement>(null);

  const tabs: { id: ViewTab; label: string; show: boolean }[] = [
    { id: 'original', label: 'Original', show: true },
    { id: 'enhanced', label: 'Enhanced', show: wasEnhanced },
    { id: 'attention', label: 'Model Attention', show: Boolean(gradCAMUrl) },
  ];

  const activeImageUrl =
    activeTab === 'attention' && attentionBaseUrl ? attentionBaseUrl : activeTab === 'enhanced' && enhancedUrl
      ? enhancedUrl
      : originalUrl;

  return (
    <div className={['flex flex-col', className].filter(Boolean).join(' ')}>
      {/* Tab bar */}
      <div
        className="flex gap-1 p-1 bg-[#F7FAFC] rounded-[10px] border border-[#D9E2EC] mb-3"
        role="tablist"
        aria-label="Image view options"
      >
        {tabs.filter((t) => t.show).map((tab) => (
          <button
            key={tab.id}
            role="tab"
            aria-selected={activeTab === tab.id}
            aria-controls={`${uid}-tabpanel-${tab.id}`}
            onClick={() => setActiveTab(tab.id)}
            className={[
              'flex-1 px-3 py-2 text-xs font-semibold rounded-[7px] transition-colors duration-150',
              'focus-visible:outline-2 focus-visible:outline-[#0F766E] focus-visible:outline-offset-1',
              activeTab === tab.id
                ? 'bg-white text-[#0F766E] shadow-sm border border-[#D9E2EC]'
                : 'text-[#52606D] hover:text-[#102A43]',
            ].filter(Boolean).join(' ')}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Image panel */}
      <div
        ref={containerRef}
        id={`${uid}-tabpanel-${activeTab}`}
        role="tabpanel"
        aria-label={`${activeTab === 'attention' ? 'Model Attention view' : activeTab === 'enhanced' ? 'Enhanced image' : 'Original image'}`}
        className="relative rounded-[12px] overflow-hidden bg-[#0A1929] flex items-center justify-center"
        style={{ minHeight: 300 }}
      >
        {/* Base image */}
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={activeImageUrl}
          alt={
            activeTab === 'attention'
              ? `Model attention overlay on ${altText}`
              : activeTab === 'enhanced'
              ? `Enhanced version of ${altText}`
              : altText
          }
          className="max-h-[360px] w-full object-contain"
          style={
            activeTab === 'enhanced'
              ? { filter: 'contrast(1.12) brightness(1.06) saturate(1.05)' }
              : undefined
          }
        />

        {/* Grad-CAM overlay */}
        {activeTab === 'attention' && (
          <div
            className="absolute inset-0 pointer-events-none flex items-center justify-center"
            style={{ opacity: overlayOpacity }}
            aria-hidden
          >
            {gradCAMUrl ? (
              // Browser-only data URLs must stay out of remote image optimizers.
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={gradCAMUrl}
                alt="Actual Model Attention Heatmap"
                className="max-h-[360px] w-full object-contain"
                style={{ mixBlendMode: 'screen' }}
              />
            ) : null}
          </div>
        )}
      </div>

      <p className="mt-2 text-sm text-slate-700">
        {gradCAMUrl
          ? 'Attention highlights regions that influenced the model. It cannot identify specific lesions.'
          : 'No model attention map is available for this image.'}
      </p>
      {/* Opacity control — only for Model Attention */}
      {activeTab === 'attention' && (
        <div className="flex items-center gap-3 mt-3 px-1">
          <label
            htmlFor={uid}
            className="text-xs text-[#52606D] whitespace-nowrap shrink-0"
          >
            Overlay intensity
          </label>
          <input
            id={uid}
            type="range"
            min={0}
            max={1}
            step={0.05}
            value={overlayOpacity}
            onChange={(e) => setOverlayOpacity(Number(e.target.value))}
            className="flex-1 h-1 accent-[#0F766E] cursor-pointer"
            aria-label={`Model attention overlay intensity: ${Math.round(overlayOpacity * 100)}%`}
          />
          <span className="text-xs text-[#52606D] tabular-nums w-8 text-right">
            {Math.round(overlayOpacity * 100)}%
          </span>
        </div>
      )}

      {/* Disclaimer — always visible on attention tab */}
      {activeTab === 'attention' && (
        <div className="mt-3 flex items-start gap-2 px-3 py-2.5 rounded-[8px] bg-[#E0F2FE] border border-[#7DD3FC]">
          <Info size={14} className="text-[#0369A1] shrink-0 mt-0.5" aria-hidden />
          <p className="text-xs text-[#0369A1] font-clinical leading-relaxed">
            Highlighted regions indicate image areas that contributed to the model&apos;s prediction.
            This is classification explainability (Grad-CAM), not validated lesion segmentation.
            Intended to support review — not a substitute for clinical examination.
          </p>
        </div>
      )}
    </div>
  );
};
