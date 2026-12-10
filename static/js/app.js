
/* ==========================================================
   STEM AI PLATFORM
   APPLICATION JAVASCRIPT
   VERSION 2.0.0
   CHAT INTERFACE
   ========================================================== */

"use strict";


/* ==========================================================
   1. CONFIGURATION
   ========================================================== */

const STEM_CONFIG = {
    appName: "STEM AI",
    version: "2.0.0",
    chatEndpoint: "/web/chat",
    infoEndpoint: "/platform/info",
    maxMessageLength: 12000,
    requestTimeout: 90000,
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

    abortController: null,

    requestNumber: 0,

    connection: false
};


/* ==========================================================
   4. STOCKAGE LOCAL
   ========================================================== */

function storageGet(key) {

    try {

        return localStorage.getItem(
            STEM_CONFIG.storagePrefix + key
        );

    } catch (error) {

        console.warn("STORAGE GET ERROR:", error);

        return null;
    }
}


function storageSet(key, value) {

    try {

        localStorage.setItem(
            STEM_CONFIG.storagePrefix + key,
            value
        );

        return true;

    } catch (error) {

        console.warn("STORAGE SET ERROR:", error);

        return false;
    }
}


function storageRemove(key) {

    try {

        localStorage.removeItem(
            STEM_CONFIG.storagePrefix + key
        );

    } catch (error) {

        console.warn("STORAGE REMOVE ERROR:", error);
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


/* ==========================================================
   5. INITIALISATION
   ========================================================== */

function initializeApp() {

    initializeNavigation();

    initializeChat();

    initializeVoiceRecognition();

    initializeKeyboard();

    initializeConversationHistory();

    restoreConversation();

    initializeSuggestions();

    initializeAdditionalButtons();

    checkConnection();

    console.log(
        `${STEM_CONFIG.appName} ${STEM_CONFIG.version} initialisé.`
    );
}


if (document.readyState === "loading") {

    document.addEventListener(
        "DOMContentLoaded",
        initializeApp
    );

} else {

    initializeApp();
}


/* ==========================================================
   6. NAVIGATION ET MENU LATÉRAL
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

            window.location.href = "/description";
        }
    );

    elements.pluginsBtn?.addEventListener(
        "click",
        () => {

            closeSidebar();

            showNotification(
                "L'espace Plugins sera activé dans une prochaine mise à jour."
            );
        }
    );

    elements.settingsBtn?.addEventListener(
        "click",
        () => {

            closeSidebar();

            showNotification(
                "Les paramètres du compte seront disponibles prochainement."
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
                "L'envoi de fichiers n'est pas encore activé."
            );
        }
    );

    elements.shareBtn?.addEventListener(
        "click",
        shareConversation
    );
}


async function shareConversation() {

    const url = window.location.href;

    const shareData = {
        title: "STEM AI",
        text: "Découvrez STEM AI, votre assistant intelligent.",
        url: url
    };

    try {

        if (navigator.share) {

            await navigator.share(shareData);

        } else if (navigator.clipboard?.writeText) {

            await navigator.clipboard.writeText(url);

            showNotification(
                "Lien de la plateforme copié."
            );

        } else {

            showNotification(
                "Le partage n'est pas disponible sur ce navigateur.",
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


function initializeSuggestions() {

    document.querySelectorAll(
        ".suggestion-card"
    ).forEach(button => {

        button.addEventListener(
            "click",
            () => {

                const prompt = button.dataset.prompt;

                if (!prompt || state.loading) {
                    return;
                }

                elements.messageInput.value = prompt;

                autoResizeTextarea();

                sendMessage();
            }
        );
    });
}


function autoResizeTextarea() {

    const textarea = elements.messageInput;

    if (!textarea) return;

    textarea.style.height = "auto";

    textarea.style.height =
        Math.min(textarea.scrollHeight, 180) + "px";
}


/* ==========================================================
   9. NOUVELLE CONVERSATION
   ========================================================== */

function newConversation() {

    if (state.abortController) {

        state.requestNumber++;

        state.abortController.abort();
    }

    state.messages = [];

    state.conversationId = null;

    state.localConversationId = null;

    state.abortController = null;

    setLoading(false);

    if (elements.messagesContainer) {

        elements.messagesContainer.innerHTML = "";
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
   10. HISTORIQUE DES CONVERSATIONS
   ========================================================== */

function initializeConversationHistory() {

    const saved = storageGet("conversations");

    if (saved) {

        try {

            const parsed = JSON.parse(saved);

            if (Array.isArray(parsed)) {

                state.conversations = parsed.filter(item =>
                    item &&
                    typeof item.id === "string" &&
                    Array.isArray(item.messages)
                );
            }

        } catch (error) {

            console.error(
                "HISTORY RESTORE ERROR:",
                error
            );

            state.conversations = [];
        }
    }

    renderConversationHistory();
}


function saveConversation() {

    if (state.messages.length === 0) {
        return;
    }

    if (!state.localConversationId) {

        state.localConversationId = generateId();
    }

    const firstUserMessage = state.messages.find(
        item => item.role === "user"
    );

    const title = firstUserMessage
        ? firstUserMessage.content.slice(0, 48)
        : "Nouvelle conversation";

    const existingIndex = state.conversations.findIndex(
        item => item.id === state.localConversationId
    );

    const conversation = {
        id: state.localConversationId,
        apiConversationId: state.conversationId,
        title: title,
        messages: state.messages,
        updatedAt: Date.now()
    };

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

    container.innerHTML = "";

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

        button.appendChild(icon);

        button.appendChild(title);

        button.addEventListener(
            "click",
            () => {

                loadConversation(conversation.id);

            }
        );

        container.appendChild(button);
    });
}


function loadConversation(id) {

    const conversation = state.conversations.find(
        item => item.id === id
    );

    if (!conversation) return;

    if (state.abortController) {

        state.requestNumber++;

        state.abortController.abort();
    }

    state.localConversationId = conversation.id;

    state.conversationId =
        conversation.apiConversationId || null;

    state.messages = conversation.messages.map(item => ({
        role: item.role,
        content: item.content
    }));

    setLoading(false);

    if (elements.welcomeScreen) {

        elements.welcomeScreen.style.display = "none";
    }

    if (elements.messagesContainer) {

        elements.messagesContainer.innerHTML = "";

        state.messages.forEach(item => {

            addMessage(item.role, item.content);

        });
    }

    renderConversationHistory();

    closeSidebar();

    scrollChatToBottom();
}


function restoreConversation() {

    if (state.conversations.length === 0) {

        return;
    }

    const lastConversation = state.conversations[0];

    loadConversation(lastConversation.id);
}


/* ==========================================================
   11. ENVOI DES MESSAGES
   ========================================================== */

async function sendMessage() {

    if (state.loading) return;

    if (!elements.messageInput) return;

    const message = elements.messageInput.value.trim();

    if (!message) return;

    if (
        message.length >
        STEM_CONFIG.maxMessageLength
    ) {

        showNotification(
            "Votre message dépasse la longueur autorisée.",
            "error"
        );

        return;
    }

    elements.messageInput.value = "";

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

        if (requestId !== state.requestNumber) {
            return;
        }

        if (!response.ok) {

            throw new Error(
                data.detail ||
                data.message ||
                `Erreur HTTP ${response.status}`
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

            state.conversationId =
                data.conversation_id;
        }

        addMessage("assistant", answer);

        state.messages.push({
            role: "assistant",
            content: answer
        });

        saveConversation();

        setConnectionStatus(true);

    } catch (error) {

        if (requestId !== state.requestNumber) {
            return;
        }

        console.error(
            "STEM AI CHAT ERROR:",
            error
        );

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
   12. AFFICHAGE DES MESSAGES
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

    contentBox.appendChild(roleLabel);

    contentBox.appendChild(text);

    message.appendChild(avatar);

    message.appendChild(contentBox);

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
   13. INDICATEUR DE CHARGEMENT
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

            indicator.appendChild(avatar);

            indicator.appendChild(dots);

            elements.messagesContainer.appendChild(
                indicator
            );
        }

    } else {

        indicator?.remove();
    }

    if (loading) {

        scrollChatToBottom();
    }
}


/* ==========================================================
   14. RECONNAISSANCE VOCALE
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

    state.recognition.onresult = event => {

        const transcript =
            event.results[0][0].transcript;

        if (!elements.messageInput) return;

        elements.messageInput.value =
            elements.messageInput.value
                ? elements.messageInput.value + " " + transcript
                : transcript;

        autoResizeTextarea();

        elements.messageInput.focus();
    };

    state.recognition.onerror = event => {

        console.error(
            "VOICE ERROR:",
            event.error
        );

        showNotification(
            "Erreur pendant la reconnaissance vocale.",
            "error"
        );
    };

    state.recognition.onend = () => {

        elements.voiceBtn?.classList.remove("recording");
    };

    elements.voiceBtn?.addEventListener(
        "click",
        () => {

            try {

                state.recognition.start();

                elements.voiceBtn.classList.add(
                    "recording"
                );

                showNotification(
                    "Parlez maintenant..."
                );

            } catch (error) {

                console.error(
                    "VOICE START ERROR:",
                    error
                );

                showNotification(
                    "La reconnaissance vocale est déjà active.",
                    "error"
                );
            }
        }
    );
}


/* ==========================================================
   15. CLAVIER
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
   16. NOTIFICATIONS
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
        background: ${
            type === "error"
                ? "#572535"
                : "#183d3b"
        };
        border: 1px solid ${
            type === "error"
                ? "#a74760"
                : "#287c71"
        };
        color: white;
        font-size: 12px;
        line-height: 1.5;
        box-shadow: 0 8px 25px rgba(0,0,0,.25);
    `;

    document.body.appendChild(notification);

    window.setTimeout(() => {

        notification.remove();

    }, 3500);
}


/* ==========================================================
   17. CONNEXION À LA PLATEFORME
   ========================================================== */

function setConnectionStatus(connected) {

    state.connection = connected;

    console.log(
        connected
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
   18. API JAVASCRIPT PUBLIQUE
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

        return [...state.messages];
    },

    getConversations() {

        return [...state.conversations];
    }

};
