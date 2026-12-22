import { FR, GB, type FlagComponent } from 'country-flag-icons/react/3x2';
import { useEffect, useId, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { languages } from '../../i18n';

type Language = (typeof languages)[number];

const flags: Record<Language, FlagComponent> = { en: GB, fr: FR };

export function LanguageSwitcher() {
  const { t, i18n } = useTranslation();
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const listId = useId();

  const current = (i18n.resolvedLanguage ?? 'en') as Language;
  const CurrentFlag = flags[current];

  useEffect(() => {
    if (!open) return;
    const closeOnOutside = (event: PointerEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    };
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setOpen(false);
        triggerRef.current?.focus();
      }
    };
    document.addEventListener('pointerdown', closeOnOutside);
    document.addEventListener('keydown', closeOnEscape);
    return () => {
      document.removeEventListener('pointerdown', closeOnOutside);
      document.removeEventListener('keydown', closeOnEscape);
    };
  }, [open]);

  const choose = (lng: Language) => {
    void i18n.changeLanguage(lng);
    setOpen(false);
    triggerRef.current?.focus();
  };

  return (
    <div className="language-switcher" ref={rootRef}>
      <button
        ref={triggerRef}
        type="button"
        className="language-switcher__trigger"
        aria-label={`${t('language.label')} : ${t(`language.${current}`)}`}
        aria-expanded={open}
        aria-controls={listId}
        onClick={() => setOpen((value) => !value)}
      >
        <CurrentFlag className="language-switcher__flag" aria-hidden="true" />
      </button>

      <ul id={listId} className="language-switcher__list" hidden={!open}>
        {languages.map((lng) => {
          const Flag = flags[lng];
          const selected = lng === current;
          return (
            <li key={lng}>
              <button
                type="button"
                lang={lng}
                className="language-switcher__option"
                aria-current={selected ? 'true' : undefined}
                onClick={() => choose(lng)}
              >
                <Flag className="language-switcher__flag" aria-hidden="true" />
                <span>{t(`language.${lng}`)}</span>
                {selected && (
                  <svg className="language-switcher__check" viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M4 12.5l5 5L20 6.5" />
                  </svg>
                )}
              </button>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
