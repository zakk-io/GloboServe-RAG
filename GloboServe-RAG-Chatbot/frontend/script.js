const { createApp, ref, nextTick } = Vue;
createApp({
  setup() {
    const API_URL = 'http://localhost:8000/ask';
    const query = ref(''), messages = ref([]), loading = ref(false);
    const isRecording = ref(false), interimText = ref('');
    const messagesEl = ref(null), inputEl = ref(null);
    let recognition = null;

    const now = new Date(), h = now.getHours();
    const greeting = h < 12 ? 'Good morning' : h < 17 ? 'Good afternoon' : 'Good evening';
    const sessionStart = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

    const topics = [
      { icon: '🔑', text: 'How do I reset my password?',        sub: 'Account & security' },
      { icon: '🎫', text: 'How to escalate a support ticket?',  sub: 'Ticketing system' },
      { icon: '⏱️', text: 'What are the SLA response times?',   sub: 'Service level' },
      { icon: '🔌', text: 'How do I connect Telegram?',         sub: 'Channel integration' },
    ];

    function useQuery(s) { query.value = s; send(); }

    function autoResize() {
      const el = inputEl.value;
      if (!el) return;
      el.style.height = 'auto';
      el.style.height = Math.min(el.scrollHeight, 130) + 'px';
    }

    function formatText(t) {
      if (!t) return '';
      return t.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
        .replace(/\*\*(.*?)\*\*/g,'<strong>$1</strong>')
        .replace(/\*(.*?)\*/g,'<em>$1</em>')
        .replace(/`(.*?)`/g,'<code style="background:#eef0fe;padding:1px 6px;border-radius:5px;font-size:12.5px;color:var(--accent);font-family:monospace">$1</code>')
        .replace(/\n/g,'<br>');
    }

    async function scrollBottom() {
      await nextTick();
      if (messagesEl.value) messagesEl.value.scrollTo({ top: messagesEl.value.scrollHeight, behavior: 'smooth' });
    }

    async function doFetch(q, aMsg) {
      try {
        const res = await fetch(API_URL, {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ query: q }),
        });
        if (!res.ok) throw new Error(`Server error ${res.status}`);
        const data = await res.json();
        aMsg.loading = false;
        aMsg.content = data.answer || 'No answer found.';
      } catch (err) {
        aMsg.loading = false; aMsg.error = true;
        aMsg.content = err.message.includes('Failed to fetch')
          ? 'Unable to reach the support server. Please check your connection and try again.'
          : `Something went wrong: ${err.message}`;
      } finally {
        loading.value = false; await scrollBottom();
      }
    }

    async function send() {
      const q = query.value.trim();
      if (!q || loading.value) return;
      messages.value.push({ role: 'user', content: q });
      const aMsg = { role: 'assistant', content: '', loading: true, error: false, copied: false, liked: false, _q: q };
      messages.value.push(aMsg);
      query.value = '';
      if (inputEl.value) inputEl.value.style.height = 'auto';
      loading.value = true;
      await scrollBottom();
      await doFetch(q, aMsg);
    }

    async function retry(msg) {
      msg.error = false; msg.loading = true; msg.content = '';
      loading.value = true;
      await doFetch(msg._q, msg);
    }

    function copyMsg(msg) {
      navigator.clipboard.writeText(msg.content).then(() => {
        msg.copied = true;
        setTimeout(() => msg.copied = false, 2000);
      });
    }

    function thumbsUp(msg) { msg.liked = !msg.liked; }
    function clearChat() { messages.value = []; query.value = ''; }

    function toggleSpeech() {
      if (!('webkitSpeechRecognition' in window || 'SpeechRecognition' in window)) {
        alert('Voice input requires Chrome or Edge.'); return;
      }
      if (isRecording.value) { recognition && recognition.stop(); return; }
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      recognition = new SR();
      recognition.lang = 'en-US'; recognition.interimResults = true; recognition.continuous = false;
      recognition.onstart = () => { isRecording.value = true; };
      recognition.onend   = () => { isRecording.value = false; interimText.value = ''; };
      recognition.onresult = (e) => {
        let interim = '', final = '';
        for (let i = e.resultIndex; i < e.results.length; i++) {
          const t = e.results[i][0].transcript;
          if (e.results[i].isFinal) final += t; else interim += t;
        }
        interimText.value = interim;
        if (final) { query.value = (query.value + ' ' + final).trim(); autoResize(); }
      };
      recognition.onerror = () => { isRecording.value = false; interimText.value = ''; };
      recognition.start();
    }

    return {
      query, messages, loading, isRecording, interimText,
      messagesEl, inputEl, greeting, sessionStart, topics,
      send, useQuery, retry, copyMsg, thumbsUp, clearChat, toggleSpeech, autoResize, formatText,
    };
  }
}).mount('#app');