import { mount } from 'svelte';
import './styles/tokens.css';
import './styles/legacy.css';
import './styles/shell.css';
import './styles/components.css';
import './styles/room.css';
import './styles/preview.css';
import './styles/map.css';
import App from './App.svelte';
import { startApp } from './lib/data/store.svelte';

startApp();
mount(App, { target: document.getElementById('app')! });
