(() => {
  const MUSIC_KEY = 'sunset-stereo-music-volume';
  const SOUND_KEY = 'sunset-stereo-sound-volume';
  const DEFAULT_MUSIC = 0.34;
  const DEFAULT_SOUND = 1;
  const MUSIC_TRACK = /(?:^|[\/_-])(?:golden-hour-lounge|sunset-bonus-loop|win[1-5]|zmaxwin[12])(?:[-_.]|$)/i;

  const clamp = (value) => {
    const number = Number(value);
    return Number.isFinite(number) ? Math.min(1, Math.max(0, number)) : 0;
  };
  const readStored = (key, fallback) => {
    try {
      const raw = window.localStorage.getItem(key);
      return raw === null ? fallback : clamp(raw);
    } catch {
      return fallback;
    }
  };
  const writeStored = (key, value) => {
    try {
      window.localStorage.setItem(key, String(value));
    } catch {}
  };

  let musicVolume = readStored(MUSIC_KEY, DEFAULT_MUSIC);
  let soundVolume = readStored(SOUND_KEY, DEFAULT_SOUND);
  const media = new Set();
  const baseVolumes = new WeakMap();
  const observed = new WeakSet();

  const mediaProto = window.HTMLMediaElement?.prototype;
  const descriptor = mediaProto && Object.getOwnPropertyDescriptor(mediaProto, 'volume');
  const nativeGet = descriptor?.get;
  const nativeSet = descriptor?.set;
  const nativePlay = mediaProto?.play;
  const NativeAudio = window.Audio;

  const channelOf = (element) => {
    const source = `${element?.currentSrc || ''} ${element?.src || ''}`;
    return MUSIC_TRACK.test(source) ? 'music' : 'sound';
  };
  const channelVolume = (channel) => channel === 'music' ? musicVolume : soundVolume;
  const baseOf = (element) => baseVolumes.has(element)
    ? baseVolumes.get(element)
    : clamp(nativeGet ? nativeGet.call(element) : 1);
  const apply = (element) => {
    if (!nativeSet) return;
    const channel = channelOf(element);
    try {
      nativeSet.call(element, clamp(baseOf(element) * channelVolume(channel)));
    } catch {}
  };
  const forget = (event) => {
    media.delete(event.currentTarget);
  };
  const resync = (event) => {
    if (media.has(event.currentTarget)) apply(event.currentTarget);
  };
  const observe = (element) => {
    if (observed.has(element)) return;
    observed.add(element);
    element.addEventListener('ended', forget);
    element.addEventListener('emptied', forget);
    element.addEventListener('loadstart', resync);
  };
  const track = (element) => {
    media.add(element);
    observe(element);
  };
  const register = (element) => {
    if (!element || !(element instanceof HTMLMediaElement)) return element;
    if (!baseVolumes.has(element)) {
      baseVolumes.set(element, clamp(nativeGet ? nativeGet.call(element) : 1));
    }
    channelOf(element);
    track(element);
    apply(element);
    return element;
  };
  const applyAll = () => {
    for (const element of media) apply(element);
  };
  const setMusicVolume = (value) => {
    musicVolume = clamp(value);
    writeStored(MUSIC_KEY, musicVolume);
    applyAll();
    return musicVolume;
  };
  const setSoundVolume = (value) => {
    soundVolume = clamp(value);
    writeStored(SOUND_KEY, soundVolume);
    applyAll();
    return soundVolume;
  };

  if (descriptor?.configurable && nativeGet && nativeSet) {
    try {
      Object.defineProperty(mediaProto, 'volume', {
        configurable: true,
        enumerable: descriptor.enumerable,
        get() {
          return baseVolumes.has(this) ? baseVolumes.get(this) : nativeGet.call(this);
        },
        set(value) {
          const base = clamp(value);
          baseVolumes.set(this, base);
          track(this);
          const channel = channelOf(this);
          try {
            nativeSet.call(this, clamp(base * channelVolume(channel)));
          } catch {}
        },
      });

      if (nativePlay) {
        mediaProto.play = function (...args) {
          register(this);
          return nativePlay.apply(this, args);
        };
      }

      if (typeof NativeAudio === 'function') {
        function SunsetAudio(...args) {
          return register(new NativeAudio(...args));
        }
        SunsetAudio.prototype = NativeAudio.prototype;
        try {
          Object.setPrototypeOf(SunsetAudio, NativeAudio);
        } catch {}
        window.Audio = SunsetAudio;
      }
    } catch {}
  }

  const scan = () => {
    if (document.querySelectorAll) document.querySelectorAll('audio,video').forEach(register);
  };
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', scan, { once: true });
  } else {
    scan();
  }

  window.__sunsetAudioLevels = {
    getMusicVolume: () => musicVolume,
    setMusicVolume,
    getSoundVolume: () => soundVolume,
    setSoundVolume,
    register,
  };

  let musicApi = null;
  const wrapMusicApi = (api) => {
    if (!api || api.__sunsetMusicWrapped) return api;
    const originalSetVolume = typeof api.setVolume === 'function' ? api.setVolume : null;
    const originalGetVolume = typeof api.getVolume === 'function' ? api.getVolume : null;
    try {
      Object.defineProperty(api, '__sunsetMusicWrapped', { value: true });
    } catch {}
    if (originalSetVolume) {
      // Keep the engine music gain at 1 so the music slider is applied only once.
      try {
        originalSetVolume.call(api, 1);
      } catch {}
      writeStored(MUSIC_KEY, musicVolume);
      api.setVolume = (value) => setMusicVolume(value);
    }
    if (originalGetVolume) api.getVolume = () => musicVolume;
    return api;
  };

  try {
    Object.defineProperty(window, '__sunsetMusic', {
      configurable: true,
      enumerable: true,
      get() {
        return musicApi;
      },
      set(api) {
        musicApi = wrapMusicApi(api);
      },
    });
  } catch {}
})();
