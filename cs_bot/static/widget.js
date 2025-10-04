(() => {
    const ORIGIN = new URL(document.currentScript.src).origin;
    const TENANT = document.currentScript.dataset.tenant || "public";

    const bubble = document.createElement("button");
    bubble.textContent = "Chat";
    bubble.style.cssText = "position:fixed;right:20px;bottom:20px;background:#2563eb;color:#fff;border:none;border-radius:999px;padding:12px 16px;box-shadow:0 10px 24px rgba(0,0,0,.15);z-index:2147483647;cursor:pointer";
    document.body.appendChild(bubble);

    const panel = document.createElement("div");
    panel.style.cssText = "position:fixed;right:20px;bottom:80px;width:360px;height:520px;background:#fff;border-radius:14px;box-shadow:0 12px 32px rgba(0,0,0,.18);display:none;overflow:hidden;z-index:2147483647";
    const iframe = document.createElement("iframe");
    iframe.style.cssText = "width:100%;height:100%;border:0";
    panel.appendChild(iframe);
    document.body.appendChild(panel);

    bubble.onclick = () => panel.style.display = (panel.style.display === "none" ? "block" : "none");

    window.CSBot = {
        init({ token }) {
            const url = `${ORIGIN}/embed?tenant=${encodeURIComponent(TENANT)}#token=${encodeURIComponent(token)}`;
            iframe.src = url;
            panel.style.display = "block";
        }
    };
})();
