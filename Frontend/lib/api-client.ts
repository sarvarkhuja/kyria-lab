const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const WS_URL = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000";

class APIClient {
	private isRefreshing = false;
	private refreshSubscribers: Array<(token: string) => void> = [];

	private getHeaders(): HeadersInit {
		const token =
			typeof window !== "undefined"
				? localStorage.getItem("access_token")
				: null;
		return {
			"Content-Type": "application/json",
			...(token && { Authorization: `Bearer ${token}` }),
		};
	}

	private onRefreshed(token: string) {
		this.refreshSubscribers.forEach((callback) => callback(token));
		this.refreshSubscribers = [];
	}

	private addRefreshSubscriber(callback: (token: string) => void) {
		this.refreshSubscribers.push(callback);
	}

	async request<T>(
		endpoint: string,
		options: RequestInit = {},
		isRetry = false
	): Promise<T> {
		try {
			const response = await fetch(`${API_URL}${endpoint}`, {
				...options,
				headers: {
					...this.getHeaders(),
					...options.headers,
				},
			});

			if (response.status === 401 && !isRetry) {
				if (!this.isRefreshing) {
					this.isRefreshing = true;
					try {
						const newToken = await this.refreshToken();
						this.isRefreshing = false;
						this.onRefreshed(newToken);
						return this.request(endpoint, options, true);
					} catch (refreshError) {
						this.isRefreshing = false;
						if (typeof window !== "undefined") {
							localStorage.removeItem("access_token");
							localStorage.removeItem("refresh_token");
							window.location.href = "/login";
						}
						throw refreshError;
					}
				} else {
					// Wait for the token to be refreshed
					return new Promise((resolve, reject) => {
						this.addRefreshSubscriber((token: string) => {
							resolve(this.request(endpoint, options, true));
						});
					});
				}
			}

			if (!response.ok) {
				const error = await response
					.json()
					.catch(() => ({ message: "API request failed" }));
				throw new Error(error.detail || error.message || "API request failed");
			}

			const contentType = response.headers.get("content-type");
			if (contentType && contentType.includes("application/json")) {
				return response.json();
			}

			return {} as T;
		} catch (error) {
			if (error instanceof Error) {
				throw error;
			}
			throw new Error("Network error occurred");
		}
	}

	async login(email: string, password: string) {
		// FastAPI OAuth2 expects form data for token endpoint
		const formData = new URLSearchParams();
		formData.append("username", email);
		formData.append("password", password);

		const response = await fetch(`${API_URL}/api/v1/auth/token`, {
			method: "POST",
			headers: {
				"Content-Type": "application/x-www-form-urlencoded",
			},
			body: formData,
		});

		if (!response.ok) {
			const error = await response
				.json()
				.catch(() => ({ detail: "Login failed" }));
			throw new Error(error.detail || "Invalid credentials");
		}

		const data = await response.json();

		if (typeof window !== "undefined") {
			localStorage.setItem("access_token", data.access_token);
			if (data.refresh_token) {
				localStorage.setItem("refresh_token", data.refresh_token);
			}
		}

		return data;
	}

	async register(userData: {
		username: string;
		email: string;
		password: string;
		full_name?: string;
	}) {
		const response = await fetch(`${API_URL}/api/v1/auth/register`, {
			method: "POST",
			headers: {
				"Content-Type": "application/json",
			},
			body: JSON.stringify(userData),
		});

		if (!response.ok) {
			const error = await response
				.json()
				.catch(() => ({ detail: "Registration failed" }));
			throw new Error(error.detail || "Failed to create account");
		}

		return response.json();
	}

	async refreshToken(): Promise<string> {
		const refresh_token =
			typeof window !== "undefined"
				? localStorage.getItem("refresh_token")
				: null;
		if (!refresh_token) throw new Error("No refresh token");

		const response = await fetch(`${API_URL}/api/v1/auth/refresh`, {
			method: "POST",
			headers: {
				"Content-Type": "application/json",
			},
			body: JSON.stringify({ refresh_token }),
		});

		if (!response.ok) {
			throw new Error("Token refresh failed");
		}

		const data = await response.json();

		if (typeof window !== "undefined") {
			localStorage.setItem("access_token", data.access_token);
			if (data.refresh_token) {
				localStorage.setItem("refresh_token", data.refresh_token);
			}
		}

		return data.access_token;
	}

	async getCurrentUser() {
		return this.request("/api/v1/auth/me");
	}

	async logout() {
		try {
			await this.request("/api/v1/auth/logout", { method: "POST" });
		} catch (error) {
			console.error("Logout error:", error);
		} finally {
			if (typeof window !== "undefined") {
				localStorage.removeItem("access_token");
				localStorage.removeItem("refresh_token");
			}
		}
	}

	// Chat/Conversation methods
	async getConversations(limit = 20, ending_before?: string) {
		const params = new URLSearchParams({ limit: limit.toString() });
		if (ending_before) params.append("ending_before", ending_before);

		return this.request(`/api/v1/conversations?${params.toString()}`);
	}

	async getConversation(id: string) {
		return this.request(`/api/v1/conversations/${id}`);
	}

	async createConversation(title: string) {
		return this.request("/api/v1/conversations", {
			method: "POST",
			body: JSON.stringify({ title }),
		});
	}

	async deleteConversation(id: string) {
		return this.request(`/api/v1/conversations/${id}`, {
			method: "DELETE",
		});
	}

	async updateConversation(
		id: string,
		data: { title?: string; visibility?: string }
	) {
		return this.request(`/api/v1/conversations/${id}`, {
			method: "PATCH",
			body: JSON.stringify(data),
		});
	}

	async getMessages(conversationId: string, limit = 50) {
		const params = new URLSearchParams({ limit: limit.toString() });
		return this.request(
			`/api/v1/conversations/${conversationId}/messages?${params.toString()}`
		);
	}

	// WebSocket URL getter
	getWebSocketUrl(conversationId: string): string {
		const token =
			typeof window !== "undefined"
				? localStorage.getItem("access_token")
				: null;
		return `${WS_URL}/ws/chat/${conversationId}?token=${token}`;
	}

	// File upload
	async uploadFile(file: File) {
		const formData = new FormData();
		formData.append("file", file);

		const token =
			typeof window !== "undefined"
				? localStorage.getItem("access_token")
				: null;

		const response = await fetch(`${API_URL}/api/v1/files/upload`, {
			method: "POST",
			headers: {
				...(token && { Authorization: `Bearer ${token}` }),
			},
			body: formData,
		});

		if (!response.ok) {
			const error = await response
				.json()
				.catch(() => ({ detail: "File upload failed" }));
			throw new Error(error.detail || "Failed to upload file");
		}

		return response.json();
	}
}

export const apiClient = new APIClient();
