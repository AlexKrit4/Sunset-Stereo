(() => {
  const STORAGE_KEY = 'sunset-stereo-music-volume';
  const DEFAULT_VOLUME = 0.34;
  const clamp = (value) => {
    const number = Number(value);
    return Number.isFinite(number) ? Math.min(1, Math.max(0, number)) : 0;
  };
  const readStored = () => {
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      return raw === null ? DEFAULT_VOLUME : clamp(raw);
    } catch {
      return DEFAULT_VOLUME;
    }
  };

  let master = readStored();
  const media = new Set();
  const baseVolumes = new WeakMap();
  const observed = new WeakSet();
  const saveMaster = () => {
    try {
      window.localStorage.setItem(STORAGE_KEY, String(master));
    } catch {}
  };

  const mediaProto = window.HTMLMediaElement?.prototype;
  const descriptor = mediaProto && Object.getOwnPropertyDescriptor(mediaProto, 'volume');
  const nativeGet = descriptor?.get;
  const nativeSet = descriptor?.set;
  const nativePlay = mediaProto?.play;
  const NativeAudio = window.Audio;

  const baseOf = (element) => baseVolumes.has(element)
    ? baseVolumes.get(element)
    : clamp(nativeGet ? nativeGet.call(element) : 1);
  const apply = (element) => {
    if (!nativeSet) return;
    try {
      nativeSet.call(element, clamp(baseOf(element) * master));
    } catch {}
  };
  const forget = (event) => {
    media.delete(event.currentTarget);
  };
  const observe = (element) => {
    if (observed.has(element)) return;
    observed.add(element);
    element.addEventListener('ended', forget);
    element.addEventListener('emptied', forget);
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
    track(element);
    apply(element);
    return element;
  };
  const setMaster = (value) => {
    master = clamp(value);
    saveMaster();
    for (const element of media) apply(element);
    return master;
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
          try {
            nativeSet.call(this, clamp(base * master));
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

  window.__sunsetMasterVolume = {
    getVolume: () => master,
    setVolume: setMaster,
    register,
  };

  let musicApi = null;
  const wrapMusicApi = (api) => {
    if (!api || api.__sunsetMasterWrapped) return api;
    const originalSetVolume = typeof api.setVolume === 'function' ? api.setVolume : null;
    const originalGetVolume = typeof api.getVolume === 'function' ? api.getVolume : null;
    try {
      Object.defineProperty(api, '__sunsetMasterWrapped', { value: true });
    } catch {}
    if (originalSetVolume) {
      // Keep the engine music gain at 1 so the shared master is applied only once.
      try {
        originalSetVolume.call(api, 1);
      } catch {}
      saveMaster();
      api.setVolume = (value) => setMaster(value);
    }
    if (originalGetVolume) api.getVolume = () => master;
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
