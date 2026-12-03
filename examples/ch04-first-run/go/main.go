package main

import (
	"net/http"

	laravel "go.laravel.com"
	"go.laravel.com/config"
	"go.laravel.com/routing"
	"go.laravel.com/web"
)

func main() {
	laravel.Run(laravel.Options{
		Routes: laravel.Routes{
			API:    registerAPI,
			Health: "/up",
		},
	})
}

func registerAPI(route *routing.Router, _ *config.Config) {
	route.Get("/orders/{id}", showOrder)
}

func showOrder(request *web.Request) *web.Response {
	if request.PathValue("id") != "42" {
		return web.JSON(map[string]string{"error": "order_not_found"}).
			WithStatus(http.StatusNotFound)
	}

	return web.JSON(struct {
		ID     int    `json:"id"`
		Status string `json:"status"`
	}{ID: 42, Status: "paid"})
}
