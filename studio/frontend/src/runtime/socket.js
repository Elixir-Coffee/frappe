import { io } from "socket.io-client"
// Default import: a named JSON import breaks the production build under
// vite-plugin-pwa's Rollup pass (PR-Foundry/framework#407).
import siteConfig from "../../../../../../sites/common_site_config.json"

let socket = null
export function initSocket() {
	let { protocol, hostname, port } = window.location
	let host = port ? `${hostname}:${siteConfig.socketio_port}` : hostname
	let url = `${protocol}//${host}/${window.site_name}`

	socket = io(url, {
		withCredentials: true,
		reconnectionAttempts: 5,
	})
	return socket
}

export function useSocket() {
	return socket
}
