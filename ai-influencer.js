import { templates } from './ai-influencer-catalog.js';

const categories = ['All', 'Travel', 'At Home', 'Intimacy', 'Fashion', 'Daily Life', 'Nightlife', 'Wellness', 'Social'];
const identityGuidance = 'Use the scene for setting, light and framing. Preserve the character photo’s face, skin texture and body proportions.';

function visitOrder() {
  const following = templates.slice(12);
  for (let i = following.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [following[i], following[j]] = [following[j], following[i]];
  }
  return templates.slice(0, 12).concat(following);
}

export function createInfluencerGallery({ acceptsPhoto, hasPhoto, apply }) {
  const byId = id => document.getElementById(id);
  const filters = byId('ai-filters');
  const gallery = byId('ai-gallery');
  const status = byId('ai-status');
  const dialog = byId('ai-preview');
  const sceneImage = byId('ai-scene');
  const fileInput = byId('ai-character-file');
  const fileStatus = byId('ai-character-status');
  const use = byId('ai-use');
  const order = visitOrder();
  let activeCategory = 'All';
  let selected = null;
  let previousFocus;
  let scrollPosition = 0;
  let active = false;
  let cards = [];
  let previousWidth = 0;
  let previousColumns = 0;

  // Reserve photographic proportions before decode. Column heights are computed
  // from metadata only, so image loads never move content beneath a scrolling finger.
  function layout(force = false) {
    const width = gallery.clientWidth;
    if (!width) return;
    const columns = Number(getComputedStyle(gallery).getPropertyValue('--columns'));
    if (!force && previousWidth === width && previousColumns === columns) return;
    previousWidth = width;
    previousColumns = columns;
    const gap = 12;
    const cardWidth = (width - (columns - 1) * gap) / columns;
    const heights = Array(columns).fill(0);
    for (const { button, scene } of cards) {
      const column = heights.indexOf(Math.min(...heights));
      const height = cardWidth * scene.height / scene.width;
      Object.assign(button.style, {
        left: (column * (cardWidth + gap)) + 'px',
        top: heights[column] + 'px',
        width: cardWidth + 'px',
        height: height + 'px'
      });
      heights[column] += height + gap;
    }
    gallery.style.height = Math.max(0, Math.max(...heights) - gap) + 'px';
  }

  function showPreview(scene, button) {
    selected = scene;
    previousFocus = button;
    fileInput.value = '';
    fileStatus.textContent = hasPhoto() ? 'Your current character is selected.' : '';
    byId('ai-category').textContent = scene.category;
    byId('ai-preview-title').textContent = scene.title;
    byId('ai-description').textContent = scene.prompt;
    byId('ai-settings').textContent = [scene.model, scene.ratio].join(' · ');
    use.disabled = true;
    sceneImage.alt = scene.title;
    sceneImage.src = scene.reference;
    dialog.showModal();
  }
  sceneImage.addEventListener('load', () => { if (selected) use.disabled = false; });
  sceneImage.addEventListener('error', () => {
    use.disabled = true;
    fileStatus.textContent = 'The scene photograph could not load. Close and reopen the preview to retry.';
  });
  fileInput.addEventListener('change', () => {
    const file = fileInput.files[0];
    if (!file) return;
    if (!acceptsPhoto(file)) {
      fileInput.value = '';
      fileStatus.textContent = 'Choose a JPG, PNG or WebP under 10 MB.';
      return;
    }
    fileStatus.textContent = file.name + ' · selected locally';
  });
  use.addEventListener('click', () => {
    if (!selected || !sceneImage.complete || !sceneImage.naturalWidth) return;
    const photo = fileInput.files[0];
    apply({ ...selected, identityGuidance }, photo);
    dialog.close();
  });
  dialog.querySelector('.ai-close').addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', event => { if (event.target === dialog) dialog.close(); });
  dialog.addEventListener('close', () => {
    if (dialog.open) return;
    selected = null;
    fileInput.value = '';
    sceneImage.removeAttribute('src');
    if (location.hash === '#ai-influencer') previousFocus?.focus({ preventScroll: true });
  });

  function render() {
    const visible = order.filter(scene => activeCategory === 'All' || scene.category === activeCategory);
    cards = visible.map((scene, index) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'ai-card';
      button.dataset.template = scene.id;
      const img = document.createElement('img');
      img.alt = '';
      img.width = scene.width;
      img.height = scene.height;
      img.loading = index < 5 ? 'eager' : 'lazy';
      img.decoding = 'async';
      img.src = scene.preview;
      const caption = document.createElement('span');
      const name = document.createElement('strong');
      name.textContent = scene.title;
      const category = document.createElement('small');
      category.textContent = scene.category;
      caption.append(name, category);
      button.append(img, caption);
      button.addEventListener('click', () => showPreview(scene, button));
      return { button, scene };
    });
    gallery.replaceChildren(...cards.map(card => card.button));
    for (const button of filters.children) {
      button.setAttribute('aria-pressed', String(button.textContent === activeCategory));
    }
    status.textContent = visible.length + ' templates';
    layout(true);
  }

  filters.replaceChildren(...categories.map(category => {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = category;
    button.addEventListener('click', () => {
      if (category === activeCategory) return;
      activeCategory = category;
      render();
      window.scrollTo(0, 0);
    });
    return button;
  }));
  // Release the native modal when a mobile browser suspends the page. Keep
  // the category, photographic order and scroll position for its return.
  function closeOnSuspend() {
    if (dialog.open) dialog.close();
  }
  window.addEventListener('pagehide', closeOnSuspend);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) closeOnSuspend();
  });
  const resize = new ResizeObserver(() => layout());
  resize.observe(gallery);
  return {
    enter() {
      active = true;
      if (!cards.length) render();
      layout();
      window.scrollTo(0, scrollPosition);
    },
    leave() {
      if (!active) return;
      active = false;
      if (dialog.open) dialog.close();
    },
    rememberScroll() {
      if (active) scrollPosition = window.scrollY;
    }
  };
}
