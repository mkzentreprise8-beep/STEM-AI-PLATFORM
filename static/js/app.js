
/* ==========================================================
   STEM AI PLATFORM
   APPLICATION JAVASCRIPT
   VERSION 2.1.2
   MINIMAL CHAT INTERFACE
   ========================================================== */

"use strict";


/* ==========================================================
   1. CONFIGURATION
   ========================================================== */

const STEM_CONFIG = {
    appName: "STEM AI",
    version: "2.1.2",
    chatEndpoint: "/web/chat",
    infoEndpoint: "/platform/info",
    maxMessageLength: 12000,
    requestTimeout: 90000,
    maxConversations: 50
};

// La clé de stockage est propre au compte authentifié.
// En l'absence d'identifiant, le stockage est désactivé :
// aucun historique partagé ne doit être affiché par défaut.
const STEM_ACCOUNT_ID = Number(window.STEM_ACCOUNT_ID);
const STEM_ACCOUNT_STORAGE_PREFIX = (
    Number.isSafeInteger(STEM_ACCOUNT_ID) && STEM_ACCOUNT_ID > 0
        ? `stem_account_${STEM_ACCOUNT_ID}_`
        : null
);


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
    shareBtn: document.getElementById("shareBtn"),
    attachBtn: document.getElementById("attachBtn"),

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

    chatArea: document.getElementById("chatArea")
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

    abortController: null,
    requestNumber: 0,

    connection: false
};


/* ==========================================================
   4. STOCKAGE LOCAL
   ========================================================== */

function storageGet(key) {

    if (!STEM_ACCOUNT_STORAGE_PREFIX) return null;

    try {
        return localStorage.getItem(
            STEM_ACCOUNT_STORAGE_PREFIX + key
        );

    } catch (error) {
        console.warn("STORAGE GET ERROR:", error);
        return null;
    }
}


function storageSet(key, value) {

    if (!STEM_ACCOUNT_STORAGE_PREFIX) return false;

    try {
        localStorage.setItem(
            STEM_ACCOUNT_STORAGE_PREFIX + key,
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
        typeof message.content === "string"
    );
}


/* ==========================================================
   5. INITIALISATION
   ========================================================== */

function initializeApp() {

    initializeNavigation();
    initializeChat();
    initializeVoiceRecognition();
    initializeKeyboard();
    initializeConversationHistory();
    initializeAdditionalButtons();

    restoreConversation();

    checkConnection();

    if (!STEM_ACCOUNT_STORAGE_PREFIX) {
        console.error(
            "STEM AI : identifiant de compte absent ; stockage local désactivé."
        );
    }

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

    elements.settingsBtn?.addEventListener(
        "click",
        () => {
            closeSidebar();

            showNotification(
                "Les paramètres du compte ne sont pas encore disponibles."
            );
        }
    );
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

    elements.attachBtn?.addEventListener(
        "click",
        () => {
            showNotification(
                "L'envoi de fichiers nécessite une intégration avec le serveur."
            );
        }
    );

    elements.shareBtn?.addEventListener(
        "click",
        shareConversation
    );
}


async function shareConversation() {

    const shareData = {
        title: "STEM AI",
        text: "Découvrez STEM AI, votre assistant intelligent.",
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

    cancelCurrentRequest();

    stopVoiceRecognition();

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
        elements.messageInput.focus();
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


function saveConversation() {

    if (state.messages.length === 0) return;

    if (!state.localConversationId) {
        state.localConversationId = generateId();
    }

    const firstUserMessage = state.messages.find(
        item => item.role === "user"
    );

    const title = firstUserMessage
        ? firstUserMessage.content.slice(0, 48)
        : "Nouvelle conversation";

    const conversation = {
        id: state.localConversationId,
        apiConversationId: state.conversationId,
        title: title,
        messages: state.messages.map(item => ({
            role: item.role,
            content: item.content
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
        content: item.content
    }));

    if (elements.welcomeScreen) {
        elements.welcomeScreen.style.display = "none";
    }

    if (elements.messagesContainer) {

        elements.messagesContainer.replaceChildren();

        state.messages.forEach(item => {
            addMessage(item.role, item.content);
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


/* ==========================================================
   12. ENVOI DES MESSAGES
   ========================================================== */

async function sendMessage() {

    if (state.loading) return;

    const input = elements.messageInput;

    if (!input) return;

    const message = input.value.trim();

    if (!message) return;

    if (message.length > STEM_CONFIG.maxMessageLength) {

        showNotification(
            "Votre message dépasse la longueur autorisée.",
            "error"
        );

        return;
    }

    input.value = "";
    autoResizeTextarea();

    if (elements.welcomeScreen) {
        elements.welcomeScreen.style.display = "none";
    }

    addMessage("user", message);

    state.messages.push({
        role: "user",
        content: message
    });

    saveConversation();

    setLoading(true);

    const requestId = ++state.requestNumber;

    const controller = new AbortController();

    state.abortController = controller;

    const timeout = window.setTimeout(
        () => controller.abort(),
        STEM_CONFIG.requestTimeout
    );

    try {

        const response = await fetch(
            STEM_CONFIG.chatEndpoint,
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json",
                    "Accept": "application/json"
                },

                credentials: "same-origin",
                signal: controller.signal,

                body: JSON.stringify({
                    message: message,
                    conversation_id: state.conversationId
                })
            }
        );

        const data = await response.json().catch(
            () => ({})
        );

        if (requestId !== state.requestNumber) return;

        if (!response.ok) {

            const detail =
                data.detail ||
                data.message ||
                `Erreur HTTP ${response.status}`;

            throw new Error(
                typeof detail === "string"
                    ? detail
                    : "Une erreur est survenue sur le serveur."
            );
        }

        const answer =
            data.answer ||
            data.response ||
            data.reply;

        if (
            typeof answer !== "string" ||
            !answer.trim()
        ) {
            throw new Error(
                "STEM AI n'a pas retourné de réponse valide."
            );
        }

        if (
            data.conversation_id !== undefined &&
            data.conversation_id !== null
        ) {
            state.conversationId = data.conversation_id;
        }

        addMessage("assistant", answer);

        state.messages.push({
            role: "assistant",
            content: answer
        });

        saveConversation();

        setConnectionStatus(true);

    } catch (error) {

        if (requestId !== state.requestNumber) return;

        console.error("STEM AI CHAT ERROR:", error);

        if (error.name === "AbortError") {

            showNotification(
                "La requête a expiré ou a été annulée.",
                "error"
            );

        } else {

            showNotification(
                error.message ||
                "Une erreur de connexion est survenue.",
                "error"
            );
        }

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

function addMessage(role, content) {

    const container = elements.messagesContainer;

    if (!container) return;

    const message = document.createElement("div");

    message.className = `message ${role}`;

    const avatar = document.createElement("div");

    avatar.className = "message-avatar";
    avatar.textContent =
        role === "assistant" ? "S" : "U";

    const contentBox = document.createElement("div");

    contentBox.className = "message-content";

    const roleLabel = document.createElement("div");

    roleLabel.className = "message-role";
    roleLabel.textContent =
        role === "assistant" ? "STEM AI" : "Vous";

    const text = document.createElement("div");

    text.className = "message-text";
    text.textContent = content;
    text.style.whiteSpace = "pre-wrap";

    contentBox.append(roleLabel, text);

    message.append(avatar, contentBox);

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

            const avatar = document.createElement("div");

            avatar.className = "message-avatar";
            avatar.textContent = "S";

            const dots = document.createElement("div");

            dots.className = "typing-indicator";

            for (let i = 0; i < 3; i++) {

                const dot = document.createElement("span");
                dots.appendChild(dot);
            }

            indicator.append(avatar, dots);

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
   15. RECONNAISSANCE VOCALE
   ========================================================== */

function initializeVoiceRecognition() {

    const SpeechRecognition =
        window.SpeechRecognition ||
        window.webkitSpeechRecognition;

    if (!SpeechRecognition) {

        elements.voiceBtn?.addEventListener(
            "click",
            () => {
                showNotification(
                    "La reconnaissance vocale n'est pas prise en charge par ce navigateur.",
                    "error"
                );
            }
        );

        return;
    }

    state.recognition = new SpeechRecognition();

    state.recognition.lang = "fr-FR";
    state.recognition.continuous = false;
    state.recognition.interimResults = false;

    state.recognition.onstart = () => {

        state.voiceActive = true;

        elements.voiceBtn?.classList.add("recording");
    };

    state.recognition.onresult = event => {

        const transcript =
            event.results[0][0].transcript;

        if (!elements.messageInput) return;

        const current = elements.messageInput.value.trim();

        elements.messageInput.value = current
            ? current + " " + transcript
            : transcript;

        autoResizeTextarea();

        elements.messageInput.focus();
    };

    state.recognition.onerror = event => {

        console.error("VOICE ERROR:", event.error);

        if (event.error !== "aborted") {

            showNotification(
                "Erreur pendant la reconnaissance vocale.",
                "error"
            );
        }
    };

    state.recognition.onend = () => {

        state.voiceActive = false;

        elements.voiceBtn?.classList.remove("recording");
    };

    elements.voiceBtn?.addEventListener(
        "click",
        toggleVoiceRecognition
    );
}


function toggleVoiceRecognition() {

    if (!state.recognition) return;

    if (state.voiceActive) {

        stopVoiceRecognition();

        return;
    }

    try {

        state.recognition.start();

    } catch (error) {

        console.error("VOICE START ERROR:", error);

        showNotification(
            "Impossible de démarrer la reconnaissance vocale.",
            "error"
        );
    }
}


function stopVoiceRecognition() {

    if (!state.recognition || !state.voiceActive) return;

    try {

        state.recognition.stop();

    } catch (error) {

        console.warn("VOICE STOP ERROR:", error);
    }

    state.voiceActive = false;

    elements.voiceBtn?.classList.remove("recording");
}


/* ==========================================================
   16. CLAVIER
   ========================================================== */

function initializeKeyboard() {

    elements.messageInput?.addEventListener(
        "keydown",
        event => {

            if (
                event.key === "Enter" &&
                !event.shiftKey
            ) {

                event.preventDefault();

                sendMessage();
            }
        }
    );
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
            ? "STEM AI : connexion disponible."
            : "STEM AI : connexion indisponible."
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
