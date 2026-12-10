// ==========================================================
// STEM AI PLATFORM
// APPLICATION JAVASCRIPT
// VERSION 1.1.0
// ==========================================================

"use strict";

// ==========================================================
// CONFIGURATION
// ==========================================================

const STEM_CONFIG = {
    appName: "STEM AI",
    version: "1.1.0",
    chatEndpoint: "/web/chat",
    maxMessageLength: 10000,
    requestTimeout: 90000,
    storagePrefix: "stem_"
};

// ==========================================================
// ELEMENTS HTML
// ==========================================================

const elements = {
    sidebar: document.getElementById("sidebar"),
    overlay: document.getElementById("sidebarOverlay"),
    menuToggle: document.getElementById("menuToggle"),
    closeSidebar: document.getElementById("closeSidebar"),

    newChatBtn: document.getElementById("newChatBtn"),
    upgradeBtn: document.getElementById("upgradeBtn"),

    chatView: document.getElementById("chatView"),
    welcomeScreen: document.getElementById("welcomeScreen"),
    messagesContainer: document.getElementById("messagesContainer"),
    secondaryView: document.getElementById("secondaryView"),

    secondaryTitle: document.getElementById("secondaryTitle"),
    secondaryDescription: document.getElementById("secondaryDescription"),

    chatForm: document.getElementById("chatForm"),
    messageInput: document.getElementById("messageInput"),
    sendBtn: document.getElementById("sendBtn"),

    typingIndicator: document.getElementById("typingIndicator"),

    themeToggle: document.getElementById("themeToggle"),
    voiceBtn: document.getElementById("voiceBtn"),

    connectionStatus: document.getElementById("connectionStatus"),

    userName: document.getElementById("userName"),
    userEmail: document.getElementById("userEmail"),
    userAvatar: document.getElementById("userAvatar")
};

// ==========================================================
// ETAT DE L'APPLICATION
// ==========================================================

const state = {
    loading: false,
    currentView: "chat",
    messages: [],
    conversationId: null,
    recognition: null,
    abortController: null
};

// ==========================================================
// OUTILS DE STOCKAGE
// ==========================================================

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
    } catch (error) {
        console.warn("STORAGE SET ERROR:", error);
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

// ==========================================================
// INITIALISATION
// ==========================================================

document.addEventListener("DOMContentLoaded", initializeApp);

function initializeApp() {

    initializeTheme();
    initializeNavigation();
    initializeChat();
    initializeVoiceRecognition();
    initializeUserProfile();
    initializeKeyboard();
    restoreConversation();

    checkConnection();

    console.log(
        `${STEM_CONFIG.appName} ${STEM_CONFIG.version} initialisé.`
    );
}

// ==========================================================
// THEME
// ==========================================================

function initializeTheme() {

    const savedTheme = storageGet("theme");

    if (savedTheme === "light") {
        document.body.classList.add("light-theme");
    }

    elements.themeToggle?.addEventListener(
        "click",
        toggleTheme
    );
}

function toggleTheme() {

    document.body.classList.toggle("light-theme");

    const isLight =
        document.body.classList.contains("light-theme");

    storageSet("theme", isLight ? "light" : "dark");
}

// ==========================================================
// NAVIGATION
// ==========================================================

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

    document.querySelectorAll(".sidebar-link").forEach(button => {

        button.addEventListener("click", () => {

            const view = button.dataset.view;

            navigateTo(view);

            document.querySelectorAll(".sidebar-link").forEach(link => {
                link.classList.remove("active");
            });

            button.classList.add("active");

            closeSidebar();
        });
    });

    elements.upgradeBtn?.addEventListener("click", () => {
        navigateTo("subscription");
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

function navigateTo(view) {

    state.currentView = view;

    const titles = {
        chat: "Assistant IA",
        history: "Historique",
        memory: "Mémoire",
        explore: "Explorer STEM",
        subscription: "Abonnement",
        settings: "Paramètres"
    };

    if (elements.secondaryView) {
        elements.secondaryView.hidden = true;
    }

    if (elements.chatView) {
        elements.chatView.style.display = "none";
    }

    if (view === "chat") {

        if (elements.chatView) {
            elements.chatView.style.display = "flex";
        }

    } else {

        if (elements.secondaryView) {
            elements.secondaryView.hidden = false;
        }

        if (elements.secondaryTitle) {
            elements.secondaryTitle.textContent =
                titles[view] || "STEM AI";
        }

        const descriptions = {
            history: "Retrouvez ici vos conversations précédentes.",
            memory: "Gérez les informations que STEM AI peut mémoriser.",
            explore: "Découvrez les fonctionnalités et possibilités de STEM AI.",
            subscription: "Consultez les formules FREE, PLUS, PREMIUM et PRO.",
            settings: "Gérez les préférences de votre compte STEM AI."
        };

        if (elements.secondaryDescription) {
            elements.secondaryDescription.textContent =
                descriptions[view] || "Votre espace personnel STEM AI.";
        }
    }

    const pageTitle = document.getElementById("pageTitle");

    if (pageTitle) {
        pageTitle.textContent = titles[view] || "STEM AI";
    }
}

// ==========================================================
// PROFIL UTILISATEUR
// ==========================================================

function initializeUserProfile() {

    const savedName = storageGet("user_name");
    const savedEmail = storageGet("user_email");

    if (savedName) {
        updateUserProfile(savedName, savedEmail);
    }
}

function updateUserProfile(name, email) {

    if (name && elements.userName) {

        elements.userName.textContent = name;

        if (elements.userAvatar) {
            elements.userAvatar.textContent =
                name.charAt(0).toUpperCase();
        }

        storageSet("user_name", name);
    }

    if (email && elements.userEmail) {

        elements.userEmail.textContent = email;

        storageSet("user_email", email);
    }
}

// ==========================================================
// CHAT
// ==========================================================

function initializeChat() {

    elements.chatForm?.addEventListener("submit", event => {

        event.preventDefault();

        sendMessage();
    });

    elements.newChatBtn?.addEventListener(
        "click",
        newConversation
    );

    document.querySelectorAll(".suggestion-card").forEach(button => {

        button.addEventListener("click", () => {

            const prompt = button.dataset.prompt;

            if (!prompt || state.loading) return;

            elements.messageInput.value = prompt;

            sendMessage();
        });
    });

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

// ==========================================================
// NOUVELLE CONVERSATION
// ==========================================================

function newConversation() {

    if (state.loading) {
        state.abortController?.abort();
    }

    state.messages = [];
    state.conversationId = null;

    storageRemove("conversation_id");
    storageRemove("conversation_messages");

    if (elements.messagesContainer) {
        elements.messagesContainer.innerHTML = "";
        elements.messagesContainer.style.display = "none";
    }

    if (elements.welcomeScreen) {
        elements.welcomeScreen.style.display = "block";
    }

    if (elements.messageInput) {
        elements.messageInput.value = "";
        elements.messageInput.focus();
    }

    setLoading(false);

    navigateTo("chat");
    closeSidebar();
}

// ==========================================================
// SAUVEGARDE DE LA CONVERSATION
// ==========================================================

function saveConversation() {

    if (state.conversationId !== null) {
        storageSet(
            "conversation_id",
            String(state.conversationId)
        );
    }

    storageSet(
        "conversation_messages",
        JSON.stringify(state.messages)
    );
}

function restoreConversation() {

    const savedId = storageGet("conversation_id");
    const savedMessages = storageGet("conversation_messages");

    if (savedId) {
        state.conversationId = savedId;
    }

    if (!savedMessages) return;

    try {

        const messages = JSON.parse(savedMessages);

        if (!Array.isArray(messages)) return;

        state.messages = messages.filter(item =>
            item &&
            typeof item.content === "string" &&
            ["user", "assistant"].includes(item.role)
        );

        if (state.messages.length === 0) return;

        if (elements.welcomeScreen) {
            elements.welcomeScreen.style.display = "none";
        }

        if (elements.messagesContainer) {

            elements.messagesContainer.innerHTML = "";

            elements.messagesContainer.style.display = "block";

            state.messages.forEach(item => {
                addMessage(item.role, item.content);
            });
        }

    } catch (error) {

        console.error("RESTORE CONVERSATION ERROR:", error);

        state.messages = [];
    }
}

// ==========================================================
// ENVOI D'UN MESSAGE
// ==========================================================

async function sendMessage() {

    if (state.loading) return;

    if (!elements.messageInput) return;

    const message = elements.messageInput.value.trim();

    if (!message) return;

    if (message.length > STEM_CONFIG.maxMessageLength) {

        showNotification(
            "Votre message est trop long.",
            "error"
        );

        return;
    }

    elements.messageInput.value = "";

    autoResizeTextarea();

    navigateTo("chat");

    if (elements.welcomeScreen) {
        elements.welcomeScreen.style.display = "none";
    }

    if (elements.messagesContainer) {
        elements.messagesContainer.style.display = "block";
    }

    addMessage("user", message);

    state.messages.push({
        role: "user",
        content: message
    });

    saveConversation();

    setLoading(true);

    state.abortController = new AbortController();

    const timeout = window.setTimeout(() => {
        state.abortController?.abort();
    }, STEM_CONFIG.requestTimeout);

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

                signal: state.abortController.signal,

                body: JSON.stringify({
                    message: message,
                    conversation_id: state.conversationId
                })
            }
        );

        const data = await response.json().catch(() => ({}));

        if (!response.ok) {

            throw new Error(
                data.detail ||
                data.message ||
                `Erreur serveur HTTP ${response.status}`
            );
        }

        const answer =
            data.response ||
            data.answer ||
            data.reply;

        if (
            typeof answer !== "string" ||
            !answer.trim()
        ) {
            throw new Error(
                "Le serveur n'a pas retourné de réponse valide."
            );
        }

        if (data.conversation_id !== undefined &&
            data.conversation_id !== null) {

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

        console.error("STEM AI CHAT ERROR:", error);

        let errorMessage;

        if (error.name === "AbortError") {

            errorMessage =
                "La requête a expiré ou a été annulée. Réessayez.";

        } else {

            errorMessage =
                error.message ||
                "Une erreur de connexion est survenue.";
        }

        showNotification(errorMessage, "error");

        // Le message utilisateur reste conservé.
        // Aucune fausse réponse de l'IA n'est ajoutée.

        setConnectionStatus(false);

    } finally {

        window.clearTimeout(timeout);

        state.abortController = null;

        setLoading(false);

        elements.messageInput?.focus();
    }
}

// ==========================================================
// AFFICHAGE DES MESSAGES
// ==========================================================

function addMessage(role, content) {

    if (!elements.messagesContainer) return;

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

    contentBox.appendChild(roleLabel);
    contentBox.appendChild(text);

    message.appendChild(avatar);
    message.appendChild(contentBox);

    elements.messagesContainer.appendChild(message);

    elements.messagesContainer.scrollTop =
        elements.messagesContainer.scrollHeight;
}

// ==========================================================
// CHARGEMENT
// ==========================================================

function setLoading(loading) {

    state.loading = loading;

    if (elements.sendBtn) {
        elements.sendBtn.disabled = loading;
    }

    if (elements.messageInput) {
        elements.messageInput.disabled = loading;
    }

    if (elements.typingIndicator) {

        elements.typingIndicator.hidden = !loading;

        elements.typingIndicator.style.display =
            loading ? "flex" : "none";
    }
}

// ==========================================================
// RECONNAISSANCE VOCALE
// ==========================================================

function initializeVoiceRecognition() {

    const SpeechRecognition =
        window.SpeechRecognition ||
        window.webkitSpeechRecognition;

    if (!SpeechRecognition) {

        elements.voiceBtn?.addEventListener("click", () => {

            showNotification(
                "La saisie vocale n'est pas disponible sur ce navigateur.",
                "error"
            );
        });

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
    };

    state.recognition.onerror = event => {

        console.error("VOICE ERROR:", event.error);

        showNotification(
            "Erreur pendant la reconnaissance vocale.",
            "error"
        );
    };

    state.recognition.onend = () => {
        elements.voiceBtn?.classList.remove("recording");
    };

    elements.voiceBtn?.addEventListener("click", () => {

        try {

            state.recognition.start();

            elements.voiceBtn.classList.add("recording");

            showNotification(
                "Parlez maintenant...",
                "success"
            );

        } catch (error) {

            console.error("VOICE START ERROR:", error);

            showNotification(
                "La reconnaissance vocale est déjà active.",
                "error"
            );
        }
    });
}

// ==========================================================
// CLAVIER
// ==========================================================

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

// ==========================================================
// NOTIFICATIONS
// ==========================================================

function showNotification(message, type = "success") {

    const notification = document.createElement("div");

    notification.className = "stem-notification";

    notification.textContent = message;

    notification.style.cssText = `
        position: fixed;
        top: 85px;
        right: 20px;
        z-index: 1000;
        max-width: 320px;
        padding: 13px 17px;
        border-radius: 10px;
        background: ${type === "error" ? "#572535" : "#183d3b"};
        border: 1px solid ${type === "error" ? "#a74760" : "#287c71"};
        color: white;
        font-size: 12px;
        box-shadow: 0 8px 25px rgba(0,0,0,.25);
    `;

    document.body.appendChild(notification);

    window.setTimeout(() => {
        notification.remove();
    }, 3500);
}

// ==========================================================
// ETAT DE CONNEXION
// ==========================================================

function setConnectionStatus(connected) {

    if (!elements.connectionStatus) return;

    elements.connectionStatus.textContent =
        connected ? "Connecté" : "Hors connexion";

    elements.connectionStatus.classList.toggle(
        "connected",
        connected
    );

    elements.connectionStatus.classList.toggle(
        "disconnected",
        !connected
    );
}

async function checkConnection() {

    try {

        const response = await fetch("/platform/info", {
            method: "GET",
            headers: {
                "Accept": "application/json"
            },
            credentials: "same-origin"
        });

        setConnectionStatus(response.ok);

    } catch (error) {

        setConnectionStatus(false);
    }
}

// ==========================================================
// EXPORT PUBLIC
// ==========================================================

window.STEM_AI = {

    newConversation,

    navigateTo,

    updateUserProfile,

    showNotification,

    setConnectionStatus,

    sendMessage,

    getVersion() {
        return STEM_CONFIG.version;
    },

    getConversationId() {
        return state.conversationId;
    },

    getMessages() {
        return [...state.messages];
    }
};