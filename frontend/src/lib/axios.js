import axios from 'axios';

export const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:5004';

// Create an Axios instance for the backend API
const api = axios.create({
    baseURL: `${API_URL}/`,
    withCredentials: true,
    headers: {
        'Content-Type': 'application/json',
    },
    timeout: 30000,
});

// Add a response interceptor for error handling
api.interceptors.response.use(
    response => response,
    error => {
        console.error('API Error:', error);
        return Promise.reject(error);
    }
);

export default api;
