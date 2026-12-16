
/* ==========================================================
   STEM PLATFORM
   APPLICATION JAVASCRIPT
   VERSION 2.5.0
   MINIMAL CHAT INTERFACE
   ========================================================== */

"use strict";


/* ==========================================================
   1. CONFIGURATION
   ========================================================== */

const STEM_CONFIG = {
    appName: "STEM",
    version: "2.5.8",
    chatEndpoint: "/web/chat/stream",
    infoEndpoint: "/platform/info",
    maxMessageLength: 12000,
    requestTimeout: 300000,
    fileRequestTimeout: 260000,
    storagePrefix: "stem_",
    maxConversations: 50
};


/* ==========================================================
   2. ÉLÉMENTS HTML
   ========================================================== */

const elements = {
    sidebar: document.getElementById("sidebar"),
    overlay: document.getElementById("sidebarOverlay"),

    menuToggle: document.getElementById("openSidebar"),
    closeSidebar: document.getElementById("closeSidebar"),

    newChatBtn: document.getElementById("newChatBtn"),
    exploreBtn: document.getElementById("exploreBtn"),
    pluginsBtn: document.getElementById("pluginsBtn"),
    settingsBtn: document.getElementById("settingsBtn"),
    academyBtn: document.getElementById("academyBtn"),
    shareBtn: document.getElementById("shareBtn"),
    attachBtn: document.getElementById("attachBtn"),
    photoBtn: document.getElementById("photoBtn"),
    attachmentInput: document.getElementById("attachmentInput"),
    photoInput: document.getElementById("photoInput"),
    attachmentPreview: document.getElementById("attachmentPreview"),

    conversationHistory: document.getElementById(
        "conversationHistory"
    ),

    welcomeScreen: document.getElementById("welcomeScreen"),
    messagesContainer: document.getElementById(
        "messagesContainer"
    ),

    chatForm: document.getElementById("chatForm"),
    messageInput: document.getElementById("messageInput"),

    sendBtn: document.getElementById("sendButton"),
    voiceBtn: document.getElementById("voiceBtn"),
    languageSelect: document.getElementById("conversationLanguage"),
    settingsOverlay: document.getElementById("settingsOverlay"),
    closeSettingsBtn: document.getElementById("closeSettingsBtn"),
    saveSettingsBtn: document.getElementById("saveSettingsBtn"),
    personalitySelect: document.getElementById("personalitySelect"),
    speechRate: document.getElementById("speechRate"),
    speechRateValue: document.getElementById("speechRateValue"),
    speakToggle: document.getElementById("speakToggle"),
    audioModeBtn: document.getElementById("audioModeBtn"),
    liveModeSettingsBtn: document.getElementById("liveModeSettingsBtn"),
    liveStatus: document.getElementById("liveStatus"),
    liveStatusText: document.getElementById("liveStatusText"),
    endLiveBtn: document.getElementById("endLiveBtn"),

    chatArea: document.getElementById("chatArea"),
    subscriptionCurrent: document.getElementById("subscriptionCurrent"),
    buySubscriptionBtn: document.getElementById("buySubscriptionBtn"),
    upgradeSubscriptionBtn: document.getElementById("upgradeSubscriptionBtn"),
    currentSubscriptionBtn: document.getElementById("currentSubscriptionBtn"),
    subscriptionPurchase: document.getElementById("subscriptionPurchase"),
    subscriptionPurchaseTitle: document.getElementById("subscriptionPurchaseTitle"),
    subscriptionPlan: document.getElementById("subscriptionPlan"),
    subscriptionDuration: document.getElementById("subscriptionDuration"),
    subscriptionCurrency: document.getElementById("subscriptionCurrency"),
    subscriptionAmount: document.getElementById("subscriptionAmount"),
    subscriptionMethod: document.getElementById("subscriptionMethod"),
    subscriptionReference: document.getElementById("subscriptionReference"),
    cancelSubscriptionBtn: document.getElementById("cancelSubscriptionBtn"),
    submitSubscriptionBtn: document.getElementById("submitSubscriptionBtn"),
    subscriptionFeedback: document.getElementById("subscriptionFeedback")
};


/* ==========================================================
   3. ÉTAT DE L'APPLICATION
   ========================================================== */

const state = {
    loading: false,
    messages: [],

    conversationId: null,
    localConversationId: null,

    conversations: [],

    recognition: null,
    voiceActive: false,
    voiceTranscript: "",
    voiceInterim: "",
    voiceBaseText: "",
    voiceRecognitionFailed: false,
    selectedFile: null,
    speechEnabled: false,
    liveMode: false,
    liveRecognition: null,
    liveRestartPending: false,

    abortController: null,
    requestNumber: 0,

    connection: false
};


/* ==========================================================
   4. STOCKAGE LOCAL
   ========================================================== */

function accountStorageKey(key) {
    const account = document.body?.dataset.accountId || "guest";
    return `${STEM_CONFIG.storagePrefix}account_${account}_${key}`;
}

function storageGet(key) {

    try {
        return localStorage.getItem(
            accountStorageKey(key)
        );

    } catch (error) {
        console.warn("STORAGE GET ERROR:", error);
        return null;
    }
}


function storageSet(key, value) {

    try {
        localStorage.setItem(
            accountStorageKey(key),
            value
        );

        return true;

    } catch (error) {
        console.warn("STORAGE SET ERROR:", error);
        return false;
    }
}


function generateId() {

    if (
        window.crypto &&
        typeof window.crypto.randomUUID === "function"
    ) {
        return window.crypto.randomUUID();
    }

    return (
        Date.now().toString(36) +
        Math.random().toString(36).substring(2)
    );
}


function validateConversation(item) {

    if (
        !item ||
        typeof item.id !== "string" ||
        !Array.isArray(item.messages)
    ) {
        return false;
    }

    if (
        typeof item.title !== "string" ||
        !Number.isFinite(item.updatedAt)
    ) {
        return false;
    }

    if (
        item.apiConversationId !== null &&
        item.apiConversationId !== undefined &&
        typeof item.apiConversationId !== "string"
    ) {
        return false;
    }

    return item.messages.every(message =>
        message &&
        ["user", "assistant"].includes(message.role) &&
        typeof message.content === "string" &&
        (message.attachment === undefined || message.attachment === null ||
            (typeof message.attachment === "object" && typeof message.attachment.name === "string"))
    );
}


/* ==========================================================
   5. INITIALISATION
   ========================================================== */

function initializeApp() {

    initializeNavigation();
    initializeChat();
    initializeVoiceRecognition();
    initializeSpeechOutput();
    initializeSettings();
    initializeLiveMode();
    initializeKeyboard();
    initializeConversationHistory();
    initializeAdditionalButtons();
    // L'historique central suit le compte, même sur un autre navigateur/appareil.
    syncServerHistory();

    // Chaque nouvelle ouverture démarre sur une page vierge.
    // Les conversations précédentes restent disponibles dans l'historique.
    newConversation();

    // Sauvegarde de sécurité avant fermeture, actualisation ou mise en arrière-plan.
    window.addEventListener("pagehide", persistCurrentConversation);
    document.addEventListener("visibilitychange", () => {
        if (document.visibilityState === "hidden") {
            persistCurrentConversation();
        }
    });

    checkConnection();

    console.log(
        `${STEM_CONFIG.appName} ${STEM_CONFIG.version} initialisé.`
    );
}


if (document.readyState === "loading") {

    document.addEventListener(
        "DOMContentLoaded",
        initializeApp,
        { once: true }
    );

} else {

    initializeApp();
}


/* ==========================================================
   6. NAVIGATION
   ========================================================== */

function initializeNavigation() {

    elements.menuToggle?.addEventListener(
        "click",
        openSidebar
    );

    elements.closeSidebar?.addEventListener(
        "click",
        closeSidebar
    );

    elements.overlay?.addEventListener(
        "click",
        closeSidebar
    );

    elements.newChatBtn?.addEventListener(
        "click",
        newConversation
    );

    elements.exploreBtn?.addEventListener(
        "click",
        () => {
            closeSidebar();
            window.location.href = "/discover";
        }
    );

    elements.pluginsBtn?.addEventListener(
        "click",
        () => {
            closeSidebar();

            showNotification(
                "L'espace Plugins sera disponible après son intégration."
            );
        }
    );

    elements.academyBtn?.addEventListener("click", openAcademy);

    elements.settingsBtn?.addEventListener("click", () => {
        closeSidebar();
        openSettings();
    });
}


function openSidebar() {

    elements.sidebar?.classList.add("open");
    elements.overlay?.classList.add("active");
}


function closeSidebar() {

    elements.sidebar?.classList.remove("open");
    elements.overlay?.classList.remove("active");
}


/* ==========================================================
   7. BOUTONS SUPPLÉMENTAIRES
   ========================================================== */

function initializeAdditionalButtons() {

    elements.attachBtn?.addEventListener("click", () => elements.attachmentInput?.click());
    elements.photoBtn?.addEventListener("click", () => elements.photoInput?.click());

    elements.attachmentInput?.addEventListener("change", event => {
        const file = event.target.files?.[0];
        if (file) selectAttachment(file);
        event.target.value = "";
    });
    elements.photoInput?.addEventListener("change", event => {
        const file = event.target.files?.[0];
        if (file) selectAttachment(file);
        event.target.value = "";
    });

    elements.shareBtn?.addEventListener(
        "click",
        shareConversation
    );
}


async function shareConversation() {

    const shareData = {
        title: "STEM",
        text: "Découvrez STEM, votre assistant intelligent.",
        url: window.location.href
    };

    try {

        if (navigator.share) {

            await navigator.share(shareData);

        } else if (navigator.clipboard?.writeText) {

            await navigator.clipboard.writeText(
                window.location.href
            );

            showNotification("Lien copié.");

        } else {

            showNotification(
                "Le partage n'est pas disponible.",
                "error"
            );
        }

    } catch (error) {

        if (error.name !== "AbortError") {

            console.error("SHARE ERROR:", error);

            showNotification(
                "Impossible de partager le lien.",
                "error"
            );
        }
    }
}


/* ==========================================================
   8. INITIALISATION DU CHAT
   ========================================================== */

function initializeChat() {

    elements.chatForm?.addEventListener(
        "submit",
        event => {
            event.preventDefault();
            sendMessage();
        }
    );

    elements.messageInput?.addEventListener(
        "input",
        autoResizeTextarea
    );
}


function autoResizeTextarea() {

    const textarea = elements.messageInput;

    if (!textarea) return;

    textarea.style.height = "auto";

    textarea.style.height =
        Math.min(textarea.scrollHeight, 180) + "px";
}


/* ==========================================================
   9. ANNULATION DES REQUÊTES
   ========================================================== */

function cancelCurrentRequest() {

    state.requestNumber++;

    if (state.abortController) {

        state.abortController.abort();
        state.abortController = null;
    }

    setLoading(false);
}


/* ==========================================================
   10. NOUVELLE CONVERSATION
   ========================================================== */

function newConversation() {

    // Avant de vider l'écran, archiver la discussion active.
    // Cela protège aussi les changements de page déclenchés par l'utilisateur.
    if (state.messages.length > 0) saveConversation();

    cancelCurrentRequest();

    stopVoiceRecognition();
    state.selectedFile = null;
    renderAttachmentPreview();

    state.messages = [];
    state.conversationId = null;
    state.localConversationId = null;

    if (elements.messagesContainer) {
        elements.messagesContainer.replaceChildren();
    }

    if (elements.welcomeScreen) {
        elements.welcomeScreen.style.display = "flex";
    }

    if (elements.messageInput) {

        elements.messageInput.value = "";
        elements.messageInput.style.height = "auto";
        // Ne pas ouvrir automatiquement le clavier lors d'une nouvelle page.
    }

    closeSidebar();

    renderConversationHistory();
    scrollChatToBottom();
}


/* ==========================================================
   11. HISTORIQUE DES CONVERSATIONS
   ========================================================== */

function initializeConversationHistory() {

    const saved = storageGet("conversations");

    if (!saved) {
        state.conversations = [];
        renderConversationHistory();
        return;
    }

    try {

        const parsed = JSON.parse(saved);

        if (Array.isArray(parsed)) {

            state.conversations = parsed
                .filter(validateConversation)
                .sort((a, b) => b.updatedAt - a.updatedAt)
                .slice(0, STEM_CONFIG.maxConversations);

        } else {

            state.conversations = [];
        }

    } catch (error) {

        console.error("HISTORY RESTORE ERROR:", error);

        state.conversations = [];
    }

    renderConversationHistory();
}


async function syncServerHistory() {
    try {
        const response = await fetch("/web/history", {
            method: "GET",
            credentials: "same-origin",
            headers: { "Accept": "application/json" }
        });
        if (response.status === 401) return;
        if (!response.ok) throw new Error(`HTTP ${response.status}`);

        const data = await response.json();
        const rows = Array.isArray(data.history) ? data.history : [];
        const messages = rows
            .filter(row => row && ["user", "assistant"].includes(row.role))
            .map(row => ({ role: row.role, content: String(row.content || "") }))
            .filter(row => row.content.trim());
        if (!messages.length) return;

        const account = document.body?.dataset.accountId || "account";
        const remoteId = `server-history-${account}`;
        const firstUser = messages.find(row => row.role === "user");
        const remoteConversation = {
            id: remoteId,
            apiConversationId: null,
            title: `Historique synchronisé · ${firstUser ? firstUser.content.slice(0, 34) : "Conversations"}`,
            messages,
            updatedAt: Date.now(),
            serverBacked: true
        };

        const index = state.conversations.findIndex(item => item.id === remoteId);
        if (index >= 0) state.conversations[index] = remoteConversation;
        else state.conversations.unshift(remoteConversation);
        state.conversations.sort((a, b) => b.updatedAt - a.updatedAt);
        state.conversations = state.conversations.slice(0, STEM_CONFIG.maxConversations);
        storageSet("conversations", JSON.stringify(state.conversations));
        renderConversationHistory();
    } catch (error) {
        // Une indisponibilité temporaire du serveur ne doit jamais effacer l'historique local.
        console.warn("SERVER HISTORY SYNC ERROR:", error);
    }
}


function saveConversation() {

    if (state.messages.length === 0) return;

    if (!state.localConversationId) {
        state.localConversationId = generateId();
    }

    const firstUserMessage = state.messages.find(
        item => item.role === "user"
    );

    const title = firstUserMessage
        ? (firstUserMessage.content || firstUserMessage.attachment?.name || "Fichier joint").slice(0, 48)
        : "Nouvelle conversation";

    const conversation = {
        id: state.localConversationId,
        apiConversationId: state.conversationId,
        title: title,
        messages: state.messages.map(item => ({
            role: item.role,
            content: item.content,
            ...(item.attachment ? { attachment: item.attachment } : {})
        })),
        updatedAt: Date.now()
    };

    const existingIndex = state.conversations.findIndex(
        item => item.id === state.localConversationId
    );

    if (existingIndex >= 0) {

        state.conversations[existingIndex] = conversation;

    } else {

        state.conversations.unshift(conversation);
    }

    state.conversations.sort(
        (a, b) => b.updatedAt - a.updatedAt
    );

    state.conversations = state.conversations.slice(
        0,
        STEM_CONFIG.maxConversations
    );

    storageSet(
        "conversations",
        JSON.stringify(state.conversations)
    );

    renderConversationHistory();
}


function renderConversationHistory() {

    const container = elements.conversationHistory;

    if (!container) return;

    container.replaceChildren();

    if (state.conversations.length === 0) {

        const empty = document.createElement("p");

        empty.className = "empty-history";
        empty.textContent =
            "Vos conversations apparaîtront ici.";

        container.appendChild(empty);

        return;
    }

    state.conversations.forEach(conversation => {

        const button = document.createElement("button");

        button.type = "button";
        button.className = "history-item";

        if (
            conversation.id === state.localConversationId
        ) {
            button.classList.add("active");
        }

        const icon = document.createElement("span");
        icon.textContent = "◈";

        const title = document.createElement("span");
        title.textContent = conversation.title;

        button.append(icon, title);

        button.addEventListener(
            "click",
            () => loadConversation(conversation.id)
        );

        container.appendChild(button);
    });
}


function loadConversation(id) {

    const conversation = state.conversations.find(
        item => item.id === id
    );

    if (!conversation) return;

    cancelCurrentRequest();
    stopVoiceRecognition();

    state.localConversationId = conversation.id;

    state.conversationId =
        conversation.apiConversationId || null;

    state.messages = conversation.messages.map(item => ({
        role: item.role,
        content: item.content,
        ...(item.attachment ? { attachment: item.attachment } : {})
    }));

    if (elements.welcomeScreen) {
        elements.welcomeScreen.style.display = "none";
    }

    if (elements.messagesContainer) {

        elements.messagesContainer.replaceChildren();

        state.messages.forEach(item => {
            addMessage(item.role, item.content, item.attachment || null);
        });
    }

    renderConversationHistory();

    closeSidebar();
    scrollChatToBottom();
}


function restoreConversation() {

    if (state.conversations.length === 0) return;

    loadConversation(state.conversations[0].id);
}


function persistCurrentConversation() {

    // N'enregistre rien si la page est déjà vierge.
    if (state.messages.length > 0) {
        saveConversation();
    }
}


/* ==========================================================
   12. ENVOI DES MESSAGES
   ========================================================== */

async function sendMessage(overrideMessage = null) {

    if (state.loading) return;

    // La flèche d'envoi arrête la dictée, puis transmet le texte déjà affiché.
    // Aucun enregistrement audio n'est joint au message.
    if (state.voiceActive) stopVoiceRecognition();

    const input = elements.messageInput;

    if (!input) return;

    const message = overrideMessage !== null ? String(overrideMessage).trim() : input.value.trim();
    const selectedFile = state.selectedFile;

    if (!message && !selectedFile) return;

    if (message.length > STEM_CONFIG.maxMessageLength) {

        showNotification(
            "Votre message dépasse la longueur autorisée.",
            "error"
        );

        return;
    }

    if (overrideMessage === null) input.value = "";
    autoResizeTextarea();

    if (elements.welcomeScreen) {
        elements.welcomeScreen.style.display = "none";
    }

    const attachmentMeta = selectedFile ? {
        name: selectedFile.name || "Fichier joint",
        type: getFileMimeType(selectedFile),
        size: Number(selectedFile.size || 0)
    } : null;

    addMessage("user", message, attachmentMeta, selectedFile);

    state.messages.push({
        role: "user",
        content: message,
        ...(attachmentMeta ? { attachment: attachmentMeta } : {})
    });

    saveConversation();

    setLoading(true);

    const requestId = ++state.requestNumber;

    const controller = new AbortController();

    state.abortController = controller;

    const timeout = window.setTimeout(
        () => controller.abort(),
        selectedFile ? STEM_CONFIG.fileRequestTimeout : STEM_CONFIG.requestTimeout
    );

    let streamingArticle = null;
    let streamingAnswer = "";

    try {

        let endpoint = STEM_CONFIG.chatEndpoint;
        let requestOptions;

        if (selectedFile) {
            const formData = new FormData();
            formData.append("file", selectedFile, selectedFile.name || "fichier");
            formData.append("message", messageWithPreferences(message || "Analyse ce fichier et explique son contenu."));
            formData.append("language", elements.languageSelect?.value || "fr-FR");
            endpoint = "/web/analyze";
            requestOptions = {
                method: "POST",
                credentials: "same-origin",
                signal: controller.signal,
                body: formData
            };
        } else {
            requestOptions = {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Accept": "application/json"
                },
                credentials: "same-origin",
                signal: controller.signal,
                body: JSON.stringify({ message: messageWithPreferences(message), conversation_id: state.conversationId, language: elements.languageSelect?.value || "fr-FR" })
            };
        }

        const response = await fetch(endpoint, requestOptions);

        if (requestId !== state.requestNumber) return;

        if (!response.ok) {
            const data = await response.json().catch(() => ({}));
            const detail = data.detail || data.message || `Erreur HTTP ${response.status}`;
            throw new Error(typeof detail === "string" ? detail : "Une erreur est survenue sur le serveur.");
        }

        let answer = "";
        if (!selectedFile) {
            if (!response.body || !response.body.getReader) {
                throw new Error("Ce navigateur ne permet pas l'affichage progressif des réponses.");
            }
            const assistantArticle = document.createElement("article");
            assistantArticle.className = "message assistant is-streaming";
            streamingArticle = assistantArticle;
            const assistantContent = document.createElement("div");
            assistantContent.className = "message-content";
            const assistantText = document.createElement("div");
            assistantText.className = "message-text";
            assistantContent.appendChild(assistantText);
            assistantArticle.appendChild(assistantContent);
            elements.messagesContainer?.appendChild(assistantArticle);

            const reader = response.body.getReader();
            const decoder = new TextDecoder();
            let buffer = "";
            let completed = false;
            while (true) {
                const part = await reader.read();
                if (part.done) break;
                buffer += decoder.decode(part.value, {stream: true});
                const events = buffer.split(/\r?\n\r?\n/);
                buffer = events.pop() || "";
                for (const eventText of events) {
                    const line = eventText.split(/\r?\n/).find(line => line.startsWith("data: "));
                    if (!line) continue;
                    let event;
                    try { event = JSON.parse(line.slice(6)); } catch (_) { continue; }
                    if (event.type === "chunk" && typeof event.text === "string") {
                        answer += event.text;
                        streamingAnswer = answer;
                        document.getElementById("stemTypingIndicator")?.remove();
                        assistantText.innerHTML = formatAssistantMessage(answer);
                        scrollChatToBottom();
                    } else if (event.type === "error") {
                        throw new Error(event.message || "Erreur pendant la génération de STEM.");
                    } else if (event.type === "done") {
                        completed = true;
                    }
                }
            }
            buffer += decoder.decode();
            if (!answer.trim()) throw new Error("STEM n'a pas retourné de réponse valide.");
            if (!completed) throw new Error("La connexion a été interrompue avant la fin de la réponse.");
            assistantArticle.classList.remove("is-streaming");
            addStreamingFeedback(assistantArticle);
        } else {
            const data = await response.json().catch(() => ({}));
            answer = data.answer || data.response || data.reply;
            if (typeof answer !== "string" || !answer.trim()) {
                throw new Error("STEM n'a pas retourné de réponse valide.");
            }
            addMessage("assistant", answer);
        }
        if (state.speechEnabled || state.liveMode) speakText(answer);

        if (selectedFile) {
            state.selectedFile = null;
            renderAttachmentPreview();
        }

        state.messages.push({
            role: "assistant",
            content: answer
        });

        saveConversation();

        setConnectionStatus(true);

    } catch (error) {

        if (requestId !== state.requestNumber) return;

        console.error("STEM CHAT ERROR:", error);

        const errorMessage = error.name === "AbortError"
            ? (selectedFile
                ? "L’analyse du fichier a dépassé le délai d’attente. Le fichier est conservé : tu peux réessayer. Vérifie également les journaux Render si le problème persiste."
                : "La requête a expiré ou a été annulée.")
            : (error.message || "Une erreur de connexion est survenue.");

        // Une erreur doit rester visible dans le fil, pas seulement dans une notification éphémère.
        if (streamingArticle) {
            streamingArticle.classList.remove("is-streaming");
            const notice = document.createElement("p");
            notice.className = "message-stream-error";
            notice.textContent = streamingAnswer
                ? "La génération a été interrompue. Cette réponse peut être incomplète."
                : `STEM n’a pas pu commencer la réponse. ${errorMessage}`;
            streamingArticle.querySelector(".message-content")?.appendChild(notice);
        } else {
            addMessage("assistant", `Je n’ai pas pu terminer cette demande. ${errorMessage}`);
        }
        showNotification(errorMessage, "error");

        setConnectionStatus(false);

    } finally {

        window.clearTimeout(timeout);

        if (requestId === state.requestNumber) {

            state.abortController = null;

            setLoading(false);

            elements.messageInput?.focus();
        }
    }
}


/* ==========================================================
   13. AFFICHAGE DES MESSAGES
   ========================================================== */

function addStreamingFeedback(message) {
    if (!message) return;
    const feedback = document.createElement("div");
    feedback.className = "message-feedback";
    feedback.innerHTML = '<span>Cette réponse vous a-t-elle aidé ?</span><button type="button" data-rating="positive" aria-label="Réponse utile">Utile</button><button type="button" data-rating="negative" aria-label="Réponse non utile">À améliorer</button>';
    feedback.querySelectorAll("button[data-rating]").forEach(button => button.addEventListener("click", async () => {
        if (feedback.dataset.sent === "1") return;
        button.disabled = true;
        try {
            const response = await fetch("/web/brain/feedback", {method:"POST", credentials:"same-origin", headers:{"Content-Type":"application/json"}, body:JSON.stringify({rating:button.dataset.rating,category:"response_quality"})});
            if (!response.ok) throw new Error("Retour non enregistré");
            feedback.dataset.sent = "1";
            feedback.querySelectorAll("button").forEach(b => {b.disabled = true; b.classList.toggle("selected", b === button);});
            feedback.querySelector("span").textContent = "Merci pour votre retour.";
        } catch (_) { button.disabled = false; showNotification("Votre retour n’a pas pu être enregistré.", "error"); }
    }));
    message.appendChild(feedback);
}

function addMessage(role, content, attachment = null, fileObject = null) {

    const container = elements.messagesContainer;
    if (!container) return;

    const message = document.createElement("article");
    message.className = `message ${role}`;

    const contentBox = document.createElement("div");
    contentBox.className = "message-content";

    if (attachment) {
        const card = document.createElement("div");
        card.className = "message-attachment-card";
        card.setAttribute("aria-label", `Fichier joint : ${attachment.name || "fichier"}`);

        const mime = attachment.type || "application/octet-stream";
        if (mime.startsWith("image/") && fileObject && window.URL?.createObjectURL) {
            const image = document.createElement("img");
            image.className = "message-attachment-image";
            image.alt = attachment.name || "Image envoyée";
            image.loading = "lazy";
            const objectUrl = URL.createObjectURL(fileObject);
            image.addEventListener("load", () => URL.revokeObjectURL(objectUrl), { once: true });
            image.addEventListener("error", () => {
                URL.revokeObjectURL(objectUrl);
                image.remove();
            }, { once: true });
            image.src = objectUrl;
            card.appendChild(image);
        } else {
            const icon = document.createElement("span");
            icon.className = "message-attachment-icon";
            icon.textContent = mime.startsWith("image/") ? "▧" : mime === "application/pdf" ? "PDF" : mime.includes("spreadsheet") || mime === "text/csv" ? "XLS" : mime.includes("presentation") ? "PPT" : mime.includes("wordprocessing") ? "DOC" : mime.startsWith("audio/") ? "♫" : mime.startsWith("video/") ? "▶" : "▤";
            card.appendChild(icon);
        }

        const details = document.createElement("span");
        details.className = "message-attachment-details";
        const filename = document.createElement("strong");
        filename.className = "message-attachment-name";
        filename.textContent = attachment.name || "Fichier joint";
        const metadata = document.createElement("small");
        metadata.textContent = `${mime.startsWith("image/") ? "Image" : mime === "application/pdf" ? "Document PDF" : mime.startsWith("audio/") ? "Audio" : mime.startsWith("video/") ? "Vidéo" : "Document"} · ${formatFileSize(attachment.size || 0)}`;
        details.append(filename, metadata);
        card.appendChild(details);
        contentBox.appendChild(card);
    }

    if (content) {
        const text = document.createElement("div");
        text.className = "message-text";
        if (role === "assistant") {
            text.innerHTML = formatAssistantMessage(content);
        } else {
            text.textContent = content;
            text.style.whiteSpace = "pre-wrap";
        }
        contentBox.appendChild(text);
    }

    message.appendChild(contentBox);
    if (role === "assistant" && content) {
        const feedback = document.createElement("div");
        feedback.className = "message-feedback";
        feedback.innerHTML = '<span>Cette réponse vous a-t-elle aidé ?</span><button type="button" data-rating="positive" aria-label="Réponse utile">Utile</button><button type="button" data-rating="negative" aria-label="Réponse non utile">À améliorer</button>';
        feedback.querySelectorAll("button[data-rating]").forEach(button => button.addEventListener("click", async () => {
            if (feedback.dataset.sent === "1") return;
            button.disabled = true;
            try {
                const response = await fetch("/web/brain/feedback", {method:"POST", credentials:"same-origin", headers:{"Content-Type":"application/json"}, body:JSON.stringify({rating:button.dataset.rating,category:"response_quality"})});
                if (!response.ok) throw new Error("Retour non enregistré");
                feedback.dataset.sent = "1";
                feedback.querySelectorAll("button").forEach(b => {b.disabled = true; b.classList.toggle("selected", b === button);});
                feedback.querySelector("span").textContent = "Merci pour votre retour.";
            } catch (_) { button.disabled = false; showNotification("Votre retour n’a pas pu être enregistré.", "error"); }
        }));
        message.appendChild(feedback);
    }
    container.appendChild(message);
    scrollChatToBottom();
}


function scrollChatToBottom() {

    if (!elements.chatArea) return;

    requestAnimationFrame(() => {

        elements.chatArea.scrollTop =
            elements.chatArea.scrollHeight;
    });
}


/* ==========================================================
   14. INDICATEUR DE CHARGEMENT
   ========================================================== */

function setLoading(loading) {

    state.loading = loading;

    if (elements.sendBtn) {
        elements.sendBtn.disabled = loading;
    }

    if (elements.messageInput) {
        elements.messageInput.disabled = loading;
    }

    let indicator = document.getElementById(
        "stemTypingIndicator"
    );

    if (loading) {

        if (!indicator && elements.messagesContainer) {

            indicator = document.createElement("div");

            indicator.id = "stemTypingIndicator";
            indicator.className = "message assistant";

            const dots = document.createElement("div");

            dots.className = "typing-indicator";

            for (let i = 0; i < 3; i++) {

                const dot = document.createElement("span");
                dots.appendChild(dot);
            }

            indicator.append(dots);

            elements.messagesContainer.appendChild(
                indicator
            );
        }

        scrollChatToBottom();

    } else {

        indicator?.remove();
    }
}


/* ==========================================================
   STEM ACADEMY — CATALOGUE MULTIDISCIPLINAIRE
   ========================================================== */
const ACADEMY_COURSES={
"ia-fondamentaux-01":{id:"ia-fondamentaux-01",category:"Intelligence artificielle",level:"Débutant",title:"Les fondamentaux de l'intelligence artificielle",duration:"45 minutes",lessons:[
{title:"Comprendre l'IA",body:"L'intelligence artificielle regroupe des méthodes informatiques capables d'effectuer des tâches comme reconnaître des formes, comprendre du langage, classer des informations ou produire du contenu. Une IA n'est pas consciente : elle calcule des résultats à partir de données et de modèles."},
{title:"Comprendre l'IA générative",body:"Une IA générative produit du texte, des images, du code ou d'autres contenus à partir d'une consigne. Une réponse fluide n'est pas automatiquement vraie : vérifiez les faits importants."},
{title:"Bien utiliser l'IA",body:"Donnez un objectif clair, un contexte, des contraintes et le format attendu. Ne partagez pas de mots de passe ou de données confidentielles. Vérifiez les sources et les décisions sensibles."}],questions:[
{q:"Une IA générative sert principalement à…",a:["Produire du contenu à partir d'une consigne","Garantir que chaque information est vraie","Remplacer toute décision humaine"],correct:0},
{q:"Une réponse fluide d'une IA est…",a:["Toujours exacte","À vérifier lorsque l'enjeu est important","Une preuve de conscience"],correct:1},
{q:"Une bonne consigne contient idéalement…",a:["Seulement un mot","Un objectif, du contexte et le format attendu","Un mot de passe"],correct:1}]},
"culture-numerique-01":{id:"culture-numerique-01",category:"Compétences numériques",level:"Débutant",title:"Culture numérique et outils essentiels",duration:"35 minutes",lessons:[
{title:"Comprendre les fichiers",body:"Un fichier contient des données. PDF sert souvent au partage d'un document final, DOCX à un document modifiable, XLSX à un classeur et PNG/JPG à une image. Choisissez un format adapté et vérifiez le destinataire avant le partage."},
{title:"Naviguer sur Internet",body:"Un navigateur permet d'accéder aux sites web. Les résultats d'un moteur de recherche ne sont pas tous fiables. Vérifiez l'auteur, la date, les références et comparez plusieurs sources."},
{title:"Organiser son travail",body:"Utilisez des noms de fichiers clairs, des dossiers cohérents et des sauvegardes régulières. La synchronisation cloud facilite l'accès, mais ne remplace pas toujours une copie indépendante."}],questions:[
{q:"Quel format est couramment utilisé pour partager un document final ?",a:["EXE","PDF","MP3"],correct:1},
{q:"Pour évaluer une information en ligne, il faut…",a:["Vérifier l'auteur, la date et les sources","Se fier au premier résultat","Partager sans lire"],correct:0},
{q:"Une bonne pratique de sauvegarde consiste à…",a:["Tout garder sur un seul appareil","Supprimer les copies sans contrôle","Conserver des copies de secours"],correct:2}]},
"python-debutant-01":{id:"python-debutant-01",category:"Programmation",level:"Débutant",title:"Premiers pas en Python",duration:"40 minutes",lessons:[
{title:"Découvrir Python",body:"Python est un langage lisible utilisé pour automatiser des tâches, analyser des données, créer des applications et travailler avec l'intelligence artificielle. Un programme est une suite d'instructions exécutées par l'interpréteur."},
{title:"Variables et types",body:"Une variable associe un nom à une valeur. Exemples : age = 20, nom = 'Amina', prix = 12.5. Les types courants sont int, float, str et bool."},
{title:"Conditions et affichage",body:"print() affiche une information. Une condition if exécute un bloc selon un test. Exemple : if age >= 18: print('Majeur'). L'indentation délimite les blocs."}],questions:[
{q:"Quelle fonction affiche un texte dans la console ?",a:["print()","input_text()","show()"],correct:0},
{q:"Quel type représente une chaîne de caractères ?",a:["int","bool","str"],correct:2},
{q:"Quel mot-clé introduit une condition en Python ?",a:["repeat","if","define"],correct:1}]},
"cybersecurite-01":{id:"cybersecurite-01",category:"Cybersécurité",level:"Débutant",title:"Les bases de la cybersécurité",duration:"35 minutes",lessons:[
{title:"Protéger ses comptes",body:"Utilisez un mot de passe long et unique pour chaque service, et activez l'authentification à deux facteurs. Un gestionnaire de mots de passe aide à éviter les réutilisations."},
{title:"Reconnaître le phishing",body:"Le phishing cherche à vous pousser à révéler des informations ou ouvrir un contenu dangereux. Méfiez-vous des urgences inhabituelles et des demandes de codes. Vérifiez par un canal officiel."},
{title:"Réagir à un incident",body:"Si un compte semble compromis, changez son mot de passe depuis un appareil sûr, révoquez les sessions inconnues et prévenez le service concerné."}],questions:[
{q:"Quelle pratique protège mieux les comptes ?",a:["Réutiliser le même mot de passe","Partager son code","Mots de passe uniques et double authentification"],correct:2},
{q:"Un message inattendu demande votre code. Que faire ?",a:["Répondre rapidement","Ne pas transmettre le code et vérifier par un canal officiel","Transférer le code"],correct:1},
{q:"Après une compromission suspectée, il faut…",a:["Changer le mot de passe sur un appareil sûr et révoquer les sessions inconnues","Ignorer les alertes","Désactiver les protections"],correct:0}]}
};
let academyCurrentCourseId="ia-fondamentaux-01";
function academyCourse(){return ACADEMY_COURSES[academyCurrentCourseId]||ACADEMY_COURSES["ia-fondamentaux-01"];}
function academyProgressKey(){return `academy_${academyCurrentCourseId}`;}
function academyGetProgress(){try{const p=JSON.parse(localStorage.getItem(accountStorageKey(academyProgressKey()))||"{}");if(p.completed&&!/^STEM-\d{4}-[A-F0-9]{12}$/.test(p.serial||"")){p.completed=false;p.lesson=3;p.legacyCertificate=true;localStorage.setItem(accountStorageKey(academyProgressKey()),JSON.stringify(p));}return p;}catch(_){return {};}}
function academySaveProgress(v){try{localStorage.setItem(accountStorageKey(academyProgressKey()),JSON.stringify(v));}catch(e){showNotification("Impossible d'enregistrer la progression sur cet appareil.","error");}const lessons=Number(v.lesson||0);fetch("/web/academy/progress",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json"},body:JSON.stringify({course_id:academyCurrentCourseId,completed_lessons:lessons,status:v.completed?"completed":"in_progress",score:v.score??null,max_score:v.completed?3:null})}).catch(()=>{});}
async function academySyncProgress(){try{const r=await fetch("/web/academy/progress",{credentials:"same-origin"});if(!r.ok)return;const d=await r.json();const certificates=new Map((d.certificates||[]).map(cert=>[cert.course_id,cert]));(d.progress||[]).forEach(row=>{const key=`academy_${row.course_id}`;const current=JSON.parse(localStorage.getItem(accountStorageKey(key))||"{}");const cert=certificates.get(row.course_id);const next={...current,lesson:Math.max(Number(current.lesson||0),Number(row.completed_lessons||0)),completed:row.status==="completed"||Boolean(current.completed),score:row.score??cert?.score??current.score};if(cert){next.completed=cert.status==="valid";next.serial=cert.certificate_code;next.name=cert.learner_name;next.date=cert.issued_at;next.verificationPath="/certificates/verify/"+cert.certificate_code;}localStorage.setItem(accountStorageKey(key),JSON.stringify(next));});(d.certificates||[]).forEach(cert=>{const key=`academy_${cert.course_id}`;const current=JSON.parse(localStorage.getItem(accountStorageKey(key))||"{}");localStorage.setItem(accountStorageKey(key),JSON.stringify({...current,lesson:3,completed:cert.status==="valid",score:cert.score,serial:cert.certificate_code,name:cert.learner_name,date:cert.issued_at,verificationPath:"/certificates/verify/"+cert.certificate_code}));});if(document.getElementById("academyContent"))renderAcademyCatalog();}catch(_){/* Mode hors ligne : conserver la progression locale. */}}
function openAcademy(){closeSidebar();const root=document.getElementById("academyRoot");if(!root)return;root.innerHTML=`<div class="academy-backdrop" id="academyBackdrop"><section class="academy-panel" role="dialog" aria-modal="true" aria-labelledby="academyTitle"><header class="academy-header"><div><span class="academy-eyebrow">APPRENTISSAGE • STEM</span><h2 id="academyTitle">STEM Academy</h2><p>Des formations progressives dans plusieurs domaines.</p></div><button class="academy-close" id="academyClose" aria-label="Fermer">×</button></header><div id="academyContent"></div></section></div>`;document.getElementById("academyClose").onclick=closeAcademy;document.getElementById("academyBackdrop").addEventListener("click",e=>{if(e.target.id==="academyBackdrop")closeAcademy();});renderAcademyCatalog();academySyncProgress();}
function closeAcademy(){document.getElementById("academyRoot")?.replaceChildren();}
function renderAcademyCatalog(){const host=document.getElementById("academyContent");if(!host)return;host.innerHTML=`<div class="academy-catalog">${Object.values(ACADEMY_COURSES).map(c=>{academyCurrentCourseId=c.id;const p=academyGetProgress(),pct=p.completed?100:Math.round((p.lesson||0)/3*100);return `<article class="academy-course"><div class="academy-course-mark">✦</div><div class="academy-course-main"><span class="academy-tag">${c.category.toUpperCase()} • ${c.level.toUpperCase()}</span><h3>${c.title}</h3><p>3 leçons · ${c.duration} · Évaluation finale</p><div class="academy-progress"><span style="width:${pct}%"></span></div><small>${p.completed?"Formation validée":`Progression : ${p.lesson||0}/3 leçons`}</small><br><button class="academy-primary" data-course="${c.id}">${p.completed?"Consulter le certificat":"Commencer / continuer"} →</button></div></article>`;}).join("")}</div>`;host.querySelectorAll("[data-course]").forEach(b=>b.addEventListener("click",()=>{academyCurrentCourseId=b.dataset.course;renderAcademyContent();}));}
function renderAcademyContent(){const host=document.getElementById("academyContent");if(!host)return;const c=academyCourse(),p=academyGetProgress();if((p.lesson||0)>=3&&!p.completed){startAcademyQuiz();return;}if(p.completed){host.innerHTML=`<button class="academy-primary" id="academyBack">← Catalogue</button><div class="academy-success"><div class="academy-success-icon">✓</div><h3>Formation validée</h3><p>Résultat : ${p.score}/${c.questions.length} bonnes réponses. Votre attestation est prête.</p><button class="academy-primary" id="certificateBtn">Voir mon certificat</button></div>`;document.getElementById("academyBack").onclick=renderAcademyCatalog;document.getElementById("certificateBtn").onclick=printAcademyCertificate;return;}const n=Math.min(p.lesson||0,2),lesson=c.lessons[n];host.innerHTML=`<button class="academy-primary" id="academyBack">← Catalogue</button><div class="academy-lesson"><div class="academy-step">${c.category.toUpperCase()} · LEÇON ${n+1}/3</div><h3>${lesson.title}</h3><p>${lesson.body}</p><button class="academy-primary" id="nextLesson">${n===2?"Passer à l'évaluation":"Leçon suivante"} →</button></div>`;document.getElementById("academyBack").onclick=renderAcademyCatalog;document.getElementById("nextLesson").onclick=()=>{if(n===2){academySaveProgress({lesson:3});startAcademyQuiz();}else{academySaveProgress({lesson:n+1});renderAcademyContent();}};}
function startAcademyQuiz(){const host=document.getElementById("academyContent");if(!host)return;const c=academyCourse(),note=academyGetProgress().legacyCertificate?'<p class="academy-note">Repassez cette évaluation pour inscrire votre attestation au registre central STEM.</p>':'';host.innerHTML=`<button class="academy-primary" id="academyBack">← Catalogue</button><div class="academy-lesson">${note}<div class="academy-step">ÉVALUATION FINALE</div><h3>${c.title}</h3><form id="academyQuiz">${c.questions.map((q,i)=>`<fieldset class="academy-question"><legend>${i+1}. ${q.q}</legend>${q.a.map((a,k)=>`<label><input type="radio" name="q${i}" value="${k}" required> ${a}</label>`).join("")}</fieldset>`).join("")}<button class="academy-primary" type="submit">Valider mes réponses</button></form></div>`;document.getElementById("academyBack").onclick=renderAcademyCatalog;document.getElementById("academyQuiz").onsubmit=async e=>{e.preventDefault();const answers=c.questions.map((q,i)=>Number(new FormData(e.target).get(`q${i}`))),score=c.questions.reduce((n,q,i)=>n+(answers[i]===q.correct?1:0),0);if(score!==c.questions.length){showNotification(`Résultat : ${score}/${c.questions.length}. Relisez les leçons et recommencez.`,"error");return;}const b=e.target.querySelector('button[type="submit"]');if(b){b.disabled=true;b.textContent="Enregistrement du certificat…";}try{const r=await fetch("/web/academy/certificates",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json"},body:JSON.stringify({course_id:c.id,answers})}),d=await r.json();if(!r.ok||d.status!=="issued"||!d.certificate)throw new Error(d.detail||"Le registre STEM n'a pas confirmé le certificat.");const cert=d.certificate;academySaveProgress({lesson:3,completed:true,score,serial:cert.certificate_code,name:cert.learner_name,date:cert.issued_at,verificationPath:d.verification_path});renderAcademyContent();}catch(err){if(b){b.disabled=false;b.textContent="Valider mes réponses";}showNotification(err.message||"Impossible d'enregistrer le certificat sur le serveur.","error");}};}
function printAcademyCertificate(){const p=academyGetProgress(),c=academyCourse();if(!p.completed)return;const w=window.open("","_blank");if(!w){showNotification("Autorisez les fenêtres pop-up pour imprimer le certificat.","error");return;}const date=new Date(p.date).toLocaleDateString("fr-FR");w.document.write(`<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Certificat STEM Academy</title><style>*{box-sizing:border-box}body{margin:0;background:#f2f3f5;font-family:Georgia,serif;color:#172033}.sheet{width:min(1100px,94vw);min-height:760px;margin:35px auto;background:white;border:14px double #b28b45;padding:65px;text-align:center}.brand{font:700 15px Arial;letter-spacing:5px;color:#8b6a2e}.eyebrow{margin-top:65px;letter-spacing:7px;color:#8b6a2e;font:13px Arial}.title{font-size:48px;margin:18px 0}.name{font-size:38px;font-style:italic;border-bottom:1px solid #b28b45;padding:15px}.course{font-size:22px;line-height:1.5;margin:30px auto;max-width:760px}.seal{margin:35px auto;border:2px solid #b28b45;border-radius:50%;width:112px;height:112px;display:grid;place-items:center;color:#8b6a2e;font:bold 13px Arial}.meta{font:12px Arial;color:#596273;margin-top:35px}.issuer{font:bold 16px Arial;letter-spacing:2px;margin-top:30px}@media print{body{background:white}.sheet{margin:0;width:100%;min-height:100vh}}</style></head><body><main class="sheet"><div class="brand">STEM ACADEMY</div><div class="eyebrow">CERTIFICAT DE RÉUSSITE</div><h1 class="title">Attestation de formation</h1><p>Ce certificat est décerné à</p><div class="name">${escapeCertificate(p.name)}</div><p class="course">Pour avoir suivi et réussi la formation<br><strong>${escapeCertificate(c.title)}</strong><br>avec un résultat de ${p.score}/${c.questions.length}.</p><div class="seal">FORMATION<br>VALIDÉE</div><div class="issuer">MKZ ENTREPRISE</div><img src="${window.location.origin}/certificates/qr/${encodeURIComponent(p.serial)}" alt="QR code de vérification" style="width:116px;height:116px;object-fit:contain;margin:12px auto"><div class="meta">Délivré le ${date} · Référence ${escapeCertificate(p.serial)}<br>Vérification publique : ${escapeCertificate(new URL(p.verificationPath||("/certificates/verify/"+p.serial),window.location.origin).href)}</div></main><script>window.onload=()=>window.print()<\/script></body></html>`);w.document.close();}
function escapeCertificate(value){return String(value||"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}

/* ==========================================================
   15. ENREGISTREMENT VOCAL ET TRANSCRIPTION IA
   ========================================================== */

/* ==========================================================
   15. VOIX, LANGUES ET MODE LIVE
   ========================================================== */

function initializeSettings() {
    const savedLanguage = storageGet("conversation_language") || "fr-FR";
    const savedPersonality = storageGet("personality") || "balanced";
    const savedRate = Number(storageGet("speech_rate") || 1);
    if (elements.languageSelect) elements.languageSelect.value = savedLanguage;
    if (elements.personalitySelect) elements.personalitySelect.value = savedPersonality;
    if (elements.speechRate) elements.speechRate.value = String(Math.min(1.5, Math.max(0.75, savedRate)));
    updateSpeechRateLabel();
    elements.closeSettingsBtn?.addEventListener("click", closeSettings);
    elements.settingsOverlay?.addEventListener("click", event => { if (event.target === elements.settingsOverlay) closeSettings(); });
    elements.saveSettingsBtn?.addEventListener("click", async () => {
        storageSet("conversation_language", elements.languageSelect?.value || "fr-FR");
        storageSet("personality", elements.personalitySelect?.value || "balanced");
        storageSet("speech_rate", String(Number(elements.speechRate?.value || 1)));
        if (state.recognition) state.recognition.lang = elements.languageSelect?.value || "fr-FR";
        if (state.liveRecognition) state.liveRecognition.lang = elements.languageSelect?.value || "fr-FR";
        updateSpeechRateLabel();
        await saveLearningProfile();
        closeSettings();
        showNotification("Paramètres enregistrés.");
    });
    elements.speechRate?.addEventListener("input", updateSpeechRateLabel);
    initializeSubscriptionSettings();
    loadLearningProfile();
    document.getElementById("deleteLearningProfile")?.addEventListener("click", deleteLearningProfile);
}

async function loadLearningProfile() {
    try {
        const response = await fetch("/web/learning/profile", {credentials:"same-origin"});
        if (!response.ok) return;
        const data = await response.json(), profile = data.profile || {};
        const interests = document.getElementById("learningInterests");
        const goals = document.getElementById("learningGoals");
        const level = document.getElementById("learningLevel");
        const consent = document.getElementById("learningPersonalization");
        if (interests) interests.value = (profile.interests || []).join(", ");
        if (goals) goals.value = (profile.learning_goals || []).join(", ");
        if (level) level.value = profile.skill_level || "beginner";
        if (consent) consent.checked = Boolean(profile.personalization_enabled);
    } catch (_) { /* Profil facultatif : les paramètres locaux restent disponibles. */ }
}

async function saveLearningProfile() {
    const interests = (document.getElementById("learningInterests")?.value || "").split(",").map(x=>x.trim()).filter(Boolean).slice(0,20);
    const goals = (document.getElementById("learningGoals")?.value || "").split(",").map(x=>x.trim()).filter(Boolean).slice(0,10);
    const payload = {interests, learning_goals:goals, skill_level:document.getElementById("learningLevel")?.value || "beginner", personalization_enabled:Boolean(document.getElementById("learningPersonalization")?.checked)};
    const feedback = document.getElementById("learningProfileFeedback");
    try {
        const response = await fetch("/web/learning/profile", {method:"PUT", credentials:"same-origin", headers:{"Content-Type":"application/json"}, body:JSON.stringify(payload)});
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Profil non enregistré.");
        if (feedback) feedback.textContent = "Profil d’apprentissage enregistré.";
    } catch (error) { if (feedback) feedback.textContent = error.message || "Profil non enregistré."; }
}

async function deleteLearningProfile() {
    const feedback = document.getElementById("learningProfileFeedback");
    try {
        const response = await fetch("/web/learning/profile", {method:"DELETE", credentials:"same-origin"});
        if (!response.ok) throw new Error("Suppression impossible.");
        ["learningInterests","learningGoals"].forEach(id=>{const el=document.getElementById(id);if(el)el.value="";});
        const level=document.getElementById("learningLevel");if(level)level.value="beginner";
        const consent=document.getElementById("learningPersonalization");if(consent)consent.checked=false;
        if(feedback)feedback.textContent="Votre profil d’apprentissage a été supprimé.";
    } catch(error) {if(feedback)feedback.textContent=error.message;}
}

let subscriptionCache = null;
let subscriptionAction = "buy";

function initializeSubscriptionSettings() {
    elements.buySubscriptionBtn?.addEventListener("click", () => openSubscriptionPurchase("buy"));
    elements.upgradeSubscriptionBtn?.addEventListener("click", () => openSubscriptionPurchase("upgrade"));
    elements.currentSubscriptionBtn?.addEventListener("click", loadSubscriptionDetails);
    elements.cancelSubscriptionBtn?.addEventListener("click", () => {
        if (elements.subscriptionPurchase) elements.subscriptionPurchase.hidden = true;
        setSubscriptionFeedback("");
    });
    elements.subscriptionPlan?.addEventListener("change", updateSubscriptionPriceOptions);
    elements.subscriptionDuration?.addEventListener("change", updateSubscriptionAmount);
    elements.subscriptionCurrency?.addEventListener("change", updateSubscriptionAmount);
    elements.submitSubscriptionBtn?.addEventListener("click", submitSubscriptionRequest);
}

function setSubscriptionFeedback(message, isError = false) {
    if (!elements.subscriptionFeedback) return;
    elements.subscriptionFeedback.textContent = message;
    elements.subscriptionFeedback.classList.toggle("error", Boolean(isError));
}

async function loadSubscriptionDetails() {
    if (!elements.subscriptionCurrent) return;
    elements.subscriptionCurrent.innerHTML = '<span class="subscription-muted">Chargement…</span>';
    setSubscriptionFeedback("");
    try {
        const response = await fetch("/web/subscription", { credentials: "same-origin", headers: { "Accept": "application/json" } });
        const data = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(data.detail || "Impossible de charger votre abonnement.");
        subscriptionCache = data;
        renderSubscriptionDetails(data);
    } catch (error) {
        elements.subscriptionCurrent.textContent = error.message || "Erreur de chargement.";
        setSubscriptionFeedback(error.message || "Erreur de chargement.", true);
    }
}

function renderSubscriptionDetails(data) {
    const sub = data.subscription || {};
    const usage = data.usage || {};
    const plan = String(sub.plan || sub.current_plan || usage.plan || "FREE").toUpperCase();
    const used = Number(typeof usage === "number" ? usage : (usage.used ?? usage.requests_used ?? usage.count ?? 0));
    const rawLimit = usage.daily_limit ?? usage.limit ?? ({ FREE: 50, PLUS: 500, PREMIUM: 2000, PRO: null }[plan]);
    const limit = rawLimit === null || rawLimit === undefined ? null : Number(rawLimit);
    const remaining = usage.remaining ?? (limit === null ? "Illimité" : Math.max(0, limit - used));
    const expiry = sub.expires_at || sub.expiration_date || sub.end_date || sub.expires_on || null;
    const expiryText = expiry ? new Date(expiry).toLocaleDateString("fr-FR") : (plan === "FREE" ? "Sans expiration" : "À confirmer");
    const quotaText = limit === null ? "Illimité" : `${used} / ${limit} requêtes aujourd’hui`;
    elements.subscriptionCurrent.innerHTML = `<div><strong>Formule actuelle :</strong> ${escapeHtml(plan)}</div><div><strong>Utilisation :</strong> ${escapeHtml(quotaText)}</div><div><strong>Restant :</strong> ${escapeHtml(String(remaining))}</div><div><strong>Expiration :</strong> ${escapeHtml(expiryText)}</div>`;
}

function openSubscriptionPurchase(action) {
    subscriptionAction = action;
    if (!elements.subscriptionPurchase) return;
    elements.subscriptionPurchase.hidden = false;
    if (elements.subscriptionPurchaseTitle) elements.subscriptionPurchaseTitle.textContent = action === "upgrade" ? "Passer à une formule supérieure" : "Acheter un abonnement";
    if (action === "upgrade" && subscriptionCache) {
        const current = String(subscriptionCache.subscription?.plan || "FREE").toUpperCase();
        const rank = { FREE: 0, PLUS: 1, PREMIUM: 2, PRO: 3 };
        const next = Object.keys(rank).find(plan => rank[plan] > (rank[current] ?? 0));
        if (!next) {
            elements.subscriptionPurchase.hidden = true;
            setSubscriptionFeedback("Votre compte utilise déjà la formule PRO, la formule la plus élevée.");
            return;
        }
        if (elements.subscriptionPlan) elements.subscriptionPlan.value = next;
    }
    updateSubscriptionPriceOptions();
    setSubscriptionFeedback("");
    elements.subscriptionPurchase.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function updateSubscriptionPriceOptions() {
    if (!elements.subscriptionPlan || !elements.subscriptionDuration) return;
    const plan = elements.subscriptionPlan.value;
    const durations = plan === "PLUS" ? [7, 14] : [30];
    const labels = plan === "PLUS" ? ["7 jours — 1,99 USD", "14 jours — 7,99 USD"] : ["30 jours — " + (plan === "PREMIUM" ? "25,00" : "35,00") + " USD"];
    elements.subscriptionDuration.innerHTML = durations.map((days, i) => `<option value="${days}">${labels[i]}</option>`).join("");
    updateSubscriptionAmount();
}

function updateSubscriptionAmount() {
    if (!elements.subscriptionAmount || !elements.subscriptionPlan || !elements.subscriptionDuration) return;
    const plan = elements.subscriptionPlan.value;
    const days = Number(elements.subscriptionDuration.value);
    const usd = plan === "PLUS" ? (days === 7 ? 1.99 : 7.99) : plan === "PREMIUM" ? 25 : 35;
    const currency = elements.subscriptionCurrency?.value || "USD";
    // Pour les devises autres que USD, le montant doit être saisi selon le tarif communiqué à l'utilisateur.
    elements.subscriptionAmount.value = currency === "USD" ? usd.toFixed(2) : "";
}

async function submitSubscriptionRequest() {
    const plan = elements.subscriptionPlan?.value;
    const duration = Number(elements.subscriptionDuration?.value);
    const currency = elements.subscriptionCurrency?.value || "USD";
    const amount = Number(elements.subscriptionAmount?.value);
    const method = elements.subscriptionMethod?.value.trim();
    const reference = elements.subscriptionReference?.value.trim();
    if (!plan || !duration || !Number.isFinite(amount) || amount <= 0 || !method || !reference) {
        setSubscriptionFeedback("Complétez le montant, le moyen de paiement et la référence de transaction.", true);
        return;
    }
    if (elements.submitSubscriptionBtn) {
        elements.submitSubscriptionBtn.disabled = true;
        elements.submitSubscriptionBtn.textContent = "Envoi…";
    }
    setSubscriptionFeedback("");
    try {
        const response = await fetch("/web/subscription/payment", {
            method: "POST", credentials: "same-origin",
            headers: { "Content-Type": "application/json", "Accept": "application/json" },
            body: JSON.stringify({ plan, duration_days: duration, currency, amount, method, reference })
        });
        const data = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(data.detail || "La demande n’a pas pu être envoyée.");
        setSubscriptionFeedback("Demande enregistrée. Votre abonnement sera activé après vérification du paiement.");
        if (elements.subscriptionPurchase) elements.subscriptionPurchase.hidden = true;
        await loadSubscriptionDetails();
    } catch (error) {
        setSubscriptionFeedback(error.message || "Erreur pendant l’envoi.", true);
    } finally {
        if (elements.submitSubscriptionBtn) {
            elements.submitSubscriptionBtn.disabled = false;
            elements.submitSubscriptionBtn.textContent = "Envoyer la demande";
        }
    }
}

function openSettings() {
    if (!elements.settingsOverlay) return;
    elements.settingsOverlay.hidden = false;
    elements.settingsOverlay.setAttribute("aria-hidden", "false");
    loadSubscriptionDetails();
}

function closeSettings() {
    if (!elements.settingsOverlay) return;
    elements.settingsOverlay.hidden = true;
    elements.settingsOverlay.setAttribute("aria-hidden", "true");
}

function updateSpeechRateLabel() {
    if (elements.speechRateValue) elements.speechRateValue.textContent = `${Number(elements.speechRate?.value || 1).toFixed(2).replace(".", ",")}×`;
}

function personalityInstruction() {
    const choices = {
        balanced: "Adopte une personnalité équilibrée : naturelle, claire, respectueuse et précise.",
        friendly: "Adopte une personnalité amicale et naturelle, chaleureuse sans familiarité excessive.",
        professional: "Adopte une personnalité professionnelle, concise, structurée et directe.",
        teacher: "Adopte une personnalité pédagogique et patiente : explique progressivement et donne des exemples utiles.",
        creative: "Adopte une personnalité créative et expressive, tout en restant exacte et utile."
    };
    return choices[storageGet("personality") || "balanced"] || choices.balanced;
}

function messageWithPreferences(message) {
    return `[Préférences de réponse : ${personalityInstruction()} Réponds dans la langue choisie dans les paramètres, sauf demande contraire. Ces préférences ne remplacent pas les règles de sécurité.]\n\n${message}`;
}

function initializeSpeechOutput() {
    const saved = storageGet("speech_enabled");
    state.speechEnabled = saved === "true";
    updateSpeakButton();
    elements.speakToggle?.addEventListener("click", () => {
        state.speechEnabled = !state.speechEnabled;
        storageSet("speech_enabled", String(state.speechEnabled));
        updateSpeakButton();
        if (!state.speechEnabled) window.speechSynthesis?.cancel();
        showNotification(state.speechEnabled ? "Lecture vocale activée." : "Lecture vocale désactivée.");
    });

}

function updateSpeakButton() {
    if (!elements.speakToggle) return;
    elements.speakToggle.setAttribute("aria-pressed", String(state.speechEnabled));
    elements.speakToggle.classList.toggle("active", state.speechEnabled);
    elements.speakToggle.title = state.speechEnabled ? "Désactiver la lecture vocale" : "Lire les réponses à voix haute";
}

function speakText(value) {
    if (!window.speechSynthesis || !window.SpeechSynthesisUtterance) {
        showNotification("La synthèse vocale n'est pas disponible sur ce navigateur.", "error");
        return;
    }
    const plain = String(value || "").replace(/```[\s\S]*?```/g, " bloc de code. ").replace(/[#*_>`]/g, " ").replace(/\s+/g, " ").trim();
    if (!plain) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(plain.slice(0, 12000));
    utterance.lang = elements.languageSelect?.value || "fr-FR";
    utterance.rate = Math.min(1.5, Math.max(0.75, Number(storageGet("speech_rate") || 1)));
    utterance.pitch = 1;
    const voices = window.speechSynthesis.getVoices();
    const prefix = utterance.lang.split("-")[0].toLowerCase();
    const voice = voices.find(item => item.lang?.toLowerCase() === utterance.lang.toLowerCase()) || voices.find(item => item.lang?.toLowerCase().startsWith(prefix));
    if (voice) utterance.voice = voice;
    utterance.onend = () => { if (state.liveMode) window.setTimeout(safeStartLiveRecognition, 120); };
    utterance.onerror = () => { if (state.liveMode) window.setTimeout(safeStartLiveRecognition, 250); };
    window.speechSynthesis.speak(utterance);
}

function initializeLiveMode() {
    elements.audioModeBtn?.addEventListener("click", startLiveMode);
    elements.liveModeSettingsBtn?.addEventListener("click", () => {
        closeSettings();
        startLiveMode();
    });
    elements.endLiveBtn?.addEventListener("click", stopLiveMode);
}

function startLiveMode() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition || !window.speechSynthesis) {
        showNotification("Le Mode Live nécessite un navigateur compatible avec la reconnaissance et la synthèse vocales.", "error");
        return;
    }
    if (state.liveMode) return;
    state.liveMode = true;
    state.speechEnabled = true;
    updateSpeakButton();
    elements.liveStatus.hidden = false;
    elements.liveStatusText.textContent = "Je vous écoute…";
    elements.audioModeBtn?.classList.add("active");
    if (elements.liveModeSettingsBtn) elements.liveModeSettingsBtn.textContent = "En cours…";
    const recognition = new SpeechRecognition();
    state.liveRecognition = recognition;
    recognition.lang = elements.languageSelect?.value || "fr-FR";
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.onresult = async event => {
        const last = event.results[event.results.length - 1];
        if (!last?.isFinal || !last[0]?.transcript?.trim() || state.loading) return;
        const transcript = last[0].transcript.trim();
        elements.liveStatusText.textContent = "STEM réfléchit…";
        recognition.stop();
        await sendMessage(transcript);
        if (state.liveMode) {
            elements.liveStatusText.textContent = "Je vous écoute…";
            window.setTimeout(() => { if (state.liveMode) safeStartLiveRecognition(); }, 180);
        }
    };
    recognition.onerror = event => {
        if (event.error !== "no-speech" && event.error !== "aborted") {
            elements.liveStatusText.textContent = "Problème de microphone";
            showNotification("La reconnaissance vocale a rencontré un problème.", "error");
        }
    };
    recognition.onend = () => {
        if (state.liveMode && !state.loading && !window.speechSynthesis.speaking) {
            window.setTimeout(() => { if (state.liveMode) safeStartLiveRecognition(); }, 180);
        }
    };
    safeStartLiveRecognition();
}

function safeStartLiveRecognition() {
    if (!state.liveMode || !state.liveRecognition || state.loading || window.speechSynthesis?.speaking) return;
    try { state.liveRecognition.start(); } catch (error) { /* start may already be active */ }
}

function stopLiveMode() {
    state.liveMode = false;
    try { state.liveRecognition?.stop(); } catch (error) { /* already stopped */ }
    state.liveRecognition = null;
    window.speechSynthesis?.cancel();
    if (elements.liveStatus) elements.liveStatus.hidden = true;
    elements.audioModeBtn?.classList.remove("active");
    if (elements.liveModeSettingsBtn) elements.liveModeSettingsBtn.textContent = "Démarrer";
}

function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, char => ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"}[char]));
}

function formatAssistantMessage(value) {
    const source = escapeHtml(value).replace(/\r\n?/g, "\n");
    const blocks = source.split(/```([\w-]*)\n([\s\S]*?)```/g);
    let html = "";
    for (let i = 0; i < blocks.length; i++) {
        if (i % 3 === 1) {
            const code = blocks[i + 1] || "";
            html += `<pre class="message-code"><code>${code}</code></pre>`;
            i += 2;
            continue;
        }
        let part = blocks[i];
        part = part.replace(/^### (.+)$/gm, "<h4>$1</h4>").replace(/^## (.+)$/gm, "<h3>$1</h3>").replace(/^# (.+)$/gm, "<h2>$1</h2>");
        part = part.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/(^|[^*])\*(?!\s)(.+?)\*(?!\*)/g, "$1<em>$2</em>").replace(/`([^`]+)`/g, "<code>$1</code>");
        const lines = part.split("\n");
        let listType = null;
        let paragraph = [];
        const flushParagraph = () => { if (paragraph.length) { html += `<p>${paragraph.join("<br>")}</p>`; paragraph = []; } };
        const closeList = () => { if (listType) { html += listType === "ol" ? "</ol>" : "</ul>"; listType = null; } };
        for (let n = 0; n < lines.length; n++) {
            const line = lines[n];
            const unordered = line.match(/^\s*[-*]\s+(.+)$/);
            const ordered = line.match(/^\s*\d+[.)]\s+(.+)$/);
            const isTable = line.includes("|") && n + 1 < lines.length && /^\s*\|?\s*:?-{3,}/.test(lines[n + 1]);
            if (isTable) {
                flushParagraph(); closeList();
                const cells = value => value.trim().replace(/^\||\|$/g, "").split("|").map(cell => cell.trim());
                const headers = cells(line); n++;
                html += "<div class=\"message-table-wrap\"><table class=\"message-table\"><thead><tr>" + headers.map(cell => `<th>${cell}</th>`).join("") + "</tr></thead><tbody>";
                while (n + 1 < lines.length && lines[n + 1].includes("|")) { n++; const row = cells(lines[n]); html += "<tr>" + headers.map((_, index) => `<td>${row[index] || ""}</td>`).join("") + "</tr>"; }
                html += "</tbody></table></div>";
            } else if (unordered || ordered) {
                flushParagraph(); const nextType = ordered ? "ol" : "ul";
                if (listType !== nextType) { closeList(); html += nextType === "ol" ? "<ol>" : "<ul>"; listType = nextType; }
                html += `<li>${(ordered || unordered)[1]}</li>`;
            } else { closeList(); if (!line.trim()) flushParagraph(); else paragraph.push(line); }
        }
        flushParagraph(); closeList();
    }
    return html || "<p></p>";
}

function initializeVoiceRecognition() {
    elements.voiceBtn?.addEventListener("click", toggleVoiceRecording);
}

/*
 * Dictée vocale uniquement : le navigateur convertit la parole en texte.
 * Aucun MediaRecorder, Blob, fichier WebM ou envoi automatique n'est créé.
 * L'utilisateur envoie le texte avec le bouton flèche du formulaire.
 */
function toggleVoiceRecording() {
    if (state.voiceActive && state.recognition) {
        stopVoiceRecognition();
        showNotification("Dictée arrêtée. Vérifiez le texte, puis appuyez sur la flèche pour l'envoyer.");
        return;
    }

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
        showNotification("La dictée vocale n'est pas prise en charge par ce navigateur. Utilisez Chrome à jour et autorisez le microphone.", "error");
        return;
    }

    try {
        const recognition = new SpeechRecognition();
        recognition.lang = elements.languageSelect?.value || storageGet("conversation_language") || "fr-FR";
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.maxAlternatives = 1;

        state.voiceBaseText = String(elements.messageInput?.value || "").trim();
        state.voiceTranscript = "";
        state.voiceInterim = "";
        state.voiceRecognitionFailed = false;
        state.recognition = recognition;
        state.voiceActive = true;

        recognition.onresult = event => {
            let interim = "";
            for (let i = event.resultIndex; i < event.results.length; i++) {
                const result = event.results[i];
                const spoken = result?.[0]?.transcript || "";
                if (result.isFinal && spoken.trim()) {
                    state.voiceTranscript += `${spoken.trim()} `;
                } else if (!result.isFinal) {
                    interim += spoken;
                }
            }
            state.voiceInterim = interim;
            const combined = `${state.voiceBaseText} ${state.voiceTranscript} ${state.voiceInterim}`.trim();
            if (elements.messageInput) {
                elements.messageInput.value = combined;
                autoResizeTextarea();
                elements.messageInput.dispatchEvent(new Event("input", { bubbles: true }));
            }
        };

        recognition.onerror = event => {
            if (event.error === "not-allowed" || event.error === "service-not-allowed") {
                showNotification("Autorisez l'accès au microphone dans les paramètres du navigateur.", "error");
            } else if (event.error === "network") {
                showNotification("La reconnaissance vocale est indisponible. Vérifiez la connexion Internet et réessayez.", "error");
            } else if (event.error !== "no-speech" && event.error !== "aborted") {
                showNotification("La dictée vocale a rencontré un problème. Réessayez.", "error");
            }
            state.voiceRecognitionFailed = true;
        };

        recognition.onend = () => {
            // Ne jamais envoyer ici : le texte reste dans le champ de saisie.
            state.voiceActive = false;
            if (state.recognition === recognition) state.recognition = null;
            elements.voiceBtn?.classList.remove("recording");
            elements.voiceBtn?.setAttribute("aria-label", "Dicter un message");
            elements.voiceBtn?.setAttribute("title", "Dicter un message");
            if (elements.messageInput) autoResizeTextarea();
        };

        recognition.start();
        elements.voiceBtn?.classList.add("recording");
        elements.voiceBtn?.setAttribute("aria-label", "Arrêter la dictée vocale");
        elements.voiceBtn?.setAttribute("title", "Arrêter la dictée vocale");
        showNotification("Parlez : vos paroles apparaîtront dans le champ. Appuyez sur la flèche pour envoyer.");
    } catch (error) {
        console.error("VOICE RECOGNITION START ERROR:", error);
        state.voiceActive = false;
        state.recognition = null;
        elements.voiceBtn?.classList.remove("recording");
        showNotification("Impossible de démarrer la dictée. Vérifiez les permissions du microphone et réessayez.", "error");
    }
}

function stopVoiceRecognition() {
    const recognition = state.recognition;
    state.voiceActive = false;
    state.recognition = null;
    if (recognition) {
        // Garder le dernier texte visible et empêcher un résultat tardif de modifier
        // un message déjà envoyé.
        recognition.onresult = null;
        recognition.onerror = null;
        recognition.onend = null;
        try { recognition.stop(); } catch (error) {
            console.warn("VOICE RECOGNITION STOP ERROR:", error);
        }
    }
    elements.voiceBtn?.classList.remove("recording");
    elements.voiceBtn?.setAttribute("aria-label", "Dicter un message");
    elements.voiceBtn?.setAttribute("title", "Dicter un message");
}

function getFileMimeType(file) {
    let mime = String(file?.type || "").toLowerCase().split(";")[0].trim();
    const extension = String(file?.name || "").toLowerCase().split(".").pop();
    const extensionMime = {
        jpg:"image/jpeg",jpeg:"image/jpeg",png:"image/png",webp:"image/webp",heic:"image/heic",heif:"image/heif",
        pdf:"application/pdf",txt:"text/plain",md:"text/markdown",json:"application/json",csv:"text/csv",
        docx:"application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        xlsx:"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        pptx:"application/vnd.openxmlformats-officedocument.presentationml.presentation",
        webm:"audio/webm",ogg:"audio/ogg",opus:"audio/ogg",m4a:"audio/mp4",mp3:"audio/mpeg",wav:"audio/wav",aac:"audio/aac",flac:"audio/flac",
        mp4:"video/mp4",mov:"video/quicktime"
    };
    if ((!mime || mime === "application/octet-stream" || !Object.values(extensionMime).includes(mime)) && extensionMime[extension]) {
        mime = extensionMime[extension];
    }
    if (mime === "image/jpg") mime = "image/jpeg";
    return mime || "application/octet-stream";
}

function formatFileSize(bytes) {
    const size = Number(bytes || 0);
    if (size < 1024) return `${size} o`;
    if (size < 1024 * 1024) return `${(size / 1024).toFixed(0)} Ko`;
    return `${(size / 1024 / 1024).toFixed(2)} Mo`;
}

function selectAttachment(file) {
    const mime = getFileMimeType(file);
    const allowed = [
        "application/pdf", "text/plain", "text/markdown", "application/json", "text/csv",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "image/jpeg", "image/png", "image/webp", "image/heic", "image/heif",
        "audio/webm", "audio/ogg", "audio/mp4", "audio/mpeg", "audio/mp3", "audio/wav", "audio/x-wav", "audio/aac", "audio/flac",
        "video/mp4", "video/mpeg", "video/mov", "video/quicktime", "video/webm"
    ];
    if (!allowed.includes(mime)) {
        showNotification("Format non pris en charge. Utilisez une image, PDF, DOCX, XLSX, PPTX, TXT, CSV, audio ou vidéo.", "error");
        return;
    }
    if (file.size > 15 * 1024 * 1024) {
        showNotification("Le fichier dépasse la limite de 15 Mo.", "error");
        return;
    }
    state.selectedFile = file;
    renderAttachmentPreview();
}

function renderAttachmentPreview() {
    const host = elements.attachmentPreview;
    if (!host) return;
    host.replaceChildren();
    if (!state.selectedFile) {
        host.hidden = true;
        return;
    }
    host.hidden = false;
    const file = state.selectedFile;
    const mime = getFileMimeType(file);
    host.classList.add("attachment-preview-card");

    if (mime.startsWith("image/") && window.URL?.createObjectURL) {
        const image = document.createElement("img");
        image.className = "attachment-preview-image";
        image.alt = "Aperçu de l'image à envoyer";
        image.src = URL.createObjectURL(file);
        image.addEventListener("error", () => image.remove(), { once: true });
        host.appendChild(image);
    } else {
        const icon = document.createElement("span");
        icon.className = "attachment-preview-icon";
        icon.textContent = mime === "application/pdf" ? "PDF" : mime.includes("wordprocessing") ? "DOC" : mime.includes("spreadsheet") || mime === "text/csv" ? "XLS" : mime.includes("presentation") ? "PPT" : mime.startsWith("audio/") ? "♫" : mime.startsWith("video/") ? "▶" : "▤";
        host.appendChild(icon);
    }

    const details = document.createElement("span");
    details.className = "attachment-preview-details";
    const name = document.createElement("strong");
    name.textContent = file.name || "Fichier joint";
    const meta = document.createElement("small");
    meta.textContent = `${mime.startsWith("image/") ? "Image" : mime === "application/pdf" ? "Document PDF" : "Document"} · ${formatFileSize(file.size)}`;
    details.append(name, meta);

    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "attachment-remove";
    remove.textContent = "×";
    remove.setAttribute("aria-label", "Retirer le fichier");
    remove.addEventListener("click", () => {
        state.selectedFile = null;
        renderAttachmentPreview();
    });
    host.append(details, remove);
}


/* ==========================================================
   16. CLAVIER
   ========================================================== */

function initializeKeyboard() {
    const updateViewport = () => {
        const viewport = window.visualViewport;
        const height = viewport ? viewport.height : window.innerHeight;
        document.documentElement.style.setProperty("--stem-viewport-height", `${Math.max(240, height)}px`);
        document.documentElement.style.setProperty("--stem-keyboard-offset", `${Math.max(0, window.innerHeight - height - (viewport ? viewport.offsetTop : 0))}px`);
    };
    updateViewport();
    window.addEventListener("resize", updateViewport, { passive: true });
    window.visualViewport?.addEventListener("resize", updateViewport, { passive: true });
    window.visualViewport?.addEventListener("scroll", updateViewport, { passive: true });

    elements.messageInput?.addEventListener("focus", () => {
        updateViewport();
        // Le champ reste visible sans déplacer tout l'historique hors écran.
        requestAnimationFrame(() => elements.messageInput?.scrollIntoView({ block: "nearest", behavior: "smooth" }));
    });
    elements.messageInput?.addEventListener("keydown", event => {
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            sendMessage();
        }
    });
}


/* ==========================================================
   17. NOTIFICATIONS
   ========================================================== */

function showNotification(
    message,
    type = "success"
) {

    const notification = document.createElement("div");

    notification.className = "stem-notification";
    notification.textContent = message;

    notification.style.cssText = `
        position: fixed;
        top: 75px;
        right: 20px;
        z-index: 1000;
        max-width: 320px;
        padding: 13px 17px;
        border-radius: 10px;
        background: ${type === "error" ? "#572535" : "#303030"};
        border: 1px solid ${type === "error" ? "#a74760" : "#454545"};
        color: white;
        font-size: 13px;
        line-height: 1.5;
        box-shadow: 0 5px 20px rgba(0,0,0,.2);
    `;

    document.body.appendChild(notification);

    window.setTimeout(() => {
        notification.remove();
    }, 3500);
}


/* ==========================================================
   18. CONNEXION À LA PLATEFORME
   ========================================================== */

function setConnectionStatus(connected) {

    state.connection = Boolean(connected);

    console.log(
        state.connection
            ? "STEM : connexion disponible."
            : "STEM : connexion indisponible."
    );
}


async function checkConnection() {

    try {

        const response = await fetch(
            STEM_CONFIG.infoEndpoint,
            {
                method: "GET",

                headers: {
                    "Accept": "application/json"
                },

                credentials: "same-origin"
            }
        );

        setConnectionStatus(response.ok);

    } catch (error) {

        setConnectionStatus(false);
    }
}


/* ==========================================================
   19. API JAVASCRIPT PUBLIQUE
   ========================================================== */

window.STEM_AI = {

    newConversation,

    sendMessage,

    showNotification,

    setConnectionStatus,

    getVersion() {
        return STEM_CONFIG.version;
    },

    getConversationId() {
        return state.conversationId;
    },

    getMessages() {
        return state.messages.map(item => ({ ...item }));
    },

    getConversations() {
        return state.conversations.map(item => ({
            ...item,
            messages: item.messages.map(message => ({
                ...message
            }))
        }));
    }
};
