(() => {
  'use strict';

  const pad = value => String(value).padStart(2, '0');
  const historyClock = new Intl.DateTimeFormat('ar-JO-u-nu-latn', {
    hour: '2-digit',
    minute: '2-digit',
    numberingSystem: 'latn',
  });

  function westernDigits(value) {
    return String(value).replace(/[٠-٩۰-۹]/gu, digit => {
      const code = digit.charCodeAt(0);
      return String(code >= 0x6f0 ? code - 0x6f0 : code - 0x660);
    });
  }

  function formatHistoryTime(date) {
    return westernDigits(historyClock.format(date));
  }

  function createCalendar(time, now = new Date(), selected = null) {
    if (!/^(?:[01][0-9]|2[0-3]):[0-5][0-9]$/u.test(time)) return null;
    const [hours, minutes] = time.split(':').map(Number);
    const firstDay = selected || new Date(now);
    if (!selected && hours * 60 + minutes <= now.getHours() * 60 + now.getMinutes()) {
      firstDay.setDate(firstDay.getDate() + 1);
    }
    const localDate = firstDay.getFullYear() + pad(firstDay.getMonth() + 1) +
      pad(firstDay.getDate());
    const stamp = now.toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z');
    const uid = globalThis.crypto?.randomUUID?.() ??
      `${now.getTime()}-${Math.random().toString(36).slice(2)}`;
    // Floating date-time: keep the chosen wall-clock time for a daily reminder.
    return [
      'BEGIN:VCALENDAR',
      'VERSION:2.0',
      'PRODID:-//Rafeeq Walk//Device Calendar//AR',
      'CALSCALE:GREGORIAN',
      'BEGIN:VEVENT',
      `UID:${uid}@rafeeq-walk.local`,
      `DTSTAMP:${stamp}`,
      `DTSTART:${localDate}T${pad(hours)}${pad(minutes)}00`,
      'RRULE:FREQ=DAILY',
      'TRANSP:TRANSPARENT',
      'SUMMARY:تذكير بالمشي',
      'BEGIN:VALARM',
      'TRIGGER:PT0M',
      'ACTION:DISPLAY',
      'DESCRIPTION:حان وقت المشي',
      'END:VALARM',
      'END:VEVENT',
      'END:VCALENDAR',
      '',
    ].join('\r\n');
  }

  globalThis.walkReminder = { createCalendar, formatHistoryTime, westernDigits };
})();
