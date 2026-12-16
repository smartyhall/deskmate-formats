"use strict";
/*
 * Lightweight image viewer for documentary figures and historical excerpts.
 * The figure link still points at the original unmodified PNG, so browsers
 * without JavaScript fall back to opening that original file directly.
 */
(() => {
  const dialog = document.getElementById("figure-viewer");
  if (!dialog || typeof dialog.showModal !== "function") return;
  const title = document.getElementById("figure-viewer-title");
  const closeButton = dialog.querySelector(".figure-viewer-close");
  const stage = dialog.querySelector(".figure-viewer-stage");
  const media = dialog.querySelector(".figure-viewer-media");
  const caption = dialog.querySelector(".figure-viewer-caption");
  const meta = dialog.querySelector(".figure-viewer-meta");
  const originalLink = dialog.querySelector(".figure-viewer-original");
  const downloadLink = dialog.querySelector(".figure-viewer-download");
  let trigger = null;
  let image = null;
  let aspect = 1;

  function fit() {
    if (!dialog.open || !image) return;
    const styles = getComputedStyle(stage);
    const paddingX = parseFloat(styles.paddingLeft) + parseFloat(styles.paddingRight);
    const paddingY = parseFloat(styles.paddingTop) + parseFloat(styles.paddingBottom);
    const availableWidth = Math.max(1, stage.clientWidth - paddingX);
    const availableHeight = Math.max(1, stage.clientHeight - paddingY);
    let width = availableWidth;
    let height = width / aspect;
    if (height > availableHeight) {
      height = availableHeight;
      width = height * aspect;
    }
    width = Math.max(1, Math.floor(width));
    height = Math.max(1, Math.floor(height));
    media.style.width = width + "px";
    media.style.height = height + "px";
  }

  function open(source) {
    const figure = source.closest("figure");
    const sourceImage = figure ? figure.querySelector("img") : null;
    if (!sourceImage) return;
    trigger = source;
    const ratioWidth = Number(source.dataset.aspectW);
    const ratioHeight = Number(source.dataset.aspectH);
    aspect = ratioWidth > 0 && ratioHeight > 0 ? ratioWidth / ratioHeight : 1;
    title.textContent = source.dataset.viewerTitle || "Image viewer";
    const captionSource = figure.querySelector("figcaption");
    caption.replaceChildren();
    if (captionSource) {
      for (const node of captionSource.childNodes) caption.append(node.cloneNode(true));
    }
    const width = source.dataset.originalWidth;
    const height = source.dataset.originalHeight;
    const displayRatio = source.dataset.displayRatio;
    meta.textContent = "Original PNG: " + width + " × " + height + " pixels" +
      (displayRatio
        ? " (historical display proportions " + displayRatio + ")."
        : " (natural proportions).");
    const original = source.dataset.original;
    originalLink.href = original;
    originalLink.textContent = "Open original PNG (" + width + " × " + height + " pixels)";
    downloadLink.href = original;
    downloadLink.setAttribute("download", original.split("/").pop() || "image.png");
    if (image) image.remove();
    image = document.createElement("img");
    image.className = "figure-viewer-image" +
      (source.dataset.rendering === "smooth" ? " figure-viewer-image-smooth" : "");
    image.alt = sourceImage.alt || "";
    image.decoding = "async";
    image.width = Number(width);
    image.height = Number(height);
    image.src = original;
    media.replaceChildren(image);
    if (!dialog.open) dialog.showModal();
    fit();
  }

  function closeDialog() {
    if (dialog.open) dialog.close();
  }

  document.addEventListener("click", (event) => {
    const target = event.target instanceof Element ? event.target : null;
    const source = target ? target.closest("[data-figure-viewer]") : null;
    if (!source || event.defaultPrevented || event.button !== 0 ||
        event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    open(source);
  });
  closeButton.addEventListener("click", closeDialog);
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) closeDialog();
  });
  dialog.addEventListener("close", () => {
    if (image) {
      image.remove();
      image = null;
    }
    caption.replaceChildren();
    if (trigger && document.contains(trigger)) trigger.focus({ preventScroll: true });
    trigger = null;
  });
  window.addEventListener("resize", fit);
})();
