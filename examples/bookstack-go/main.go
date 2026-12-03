package main

import (
	"crypto/subtle"
	"embed"
	"io/fs"
	"log"
	"net/http"
	"os"

	laravel "go.laravel.com"
	"go.laravel.com/config"
	"go.laravel.com/crypt"
	"go.laravel.com/routing"
	"go.laravel.com/web"
)

//go:embed resources/views
var resources embed.FS

type account struct {
	password string
	role     string
}

var accounts = map[string]account{
	"editor@example.test": {password: "EditorLab-2026!", role: "editor"},
	"reader@example.test": {password: "ReaderLab-2026!", role: "reader"},
}

func main() {
	if os.Getenv("APP_KEY") == "" {
		if err := os.Setenv("APP_KEY", crypt.GenerateKey(crypt.AES256CBC)); err != nil {
			log.Fatal(err)
		}
	}
	path := os.Getenv("BOOKSTACK_FIXTURE_PATH")
	if path == "" {
		path = "/fixtures/pages.json"
	}
	data, err := loadFixture(path)
	if err != nil {
		log.Fatal(err)
	}
	views, err := fs.Sub(resources, "resources/views")
	if err != nil {
		log.Fatal(err)
	}
	laravel.Run(laravel.Options{
		Views: views,
		Routes: laravel.Routes{
			Web:    data.register,
			Health: "/up",
		},
	})
}

func (data fixture) register(route *routing.Router, _ *config.Config) {
	route.Get("/login", loginForm)
	route.Post("/login", login)
	route.Post("/logout", logout)
	route.Get("/", data.list)
	route.Get("/search", data.search)
	route.Get("/api/pages", data.pageIndex)
	route.Get("/api/search", data.pageSearch)
	route.Get("/books/{book}/page/{slug}", data.show)
}

func private(response *web.Response) *web.Response {
	return response.WithHeader("Cache-Control", "private, no-store")
}

func signedInRole(r *web.Request) string {
	email, _ := r.Session().Get("lab_email").(string)
	return accounts[email].role
}

func loginForm(_ *web.Request) *web.Response {
	return private(web.View("login", nil))
}

func login(r *web.Request) *web.Response {
	if err := r.ParseForm(); err != nil {
		return private(web.Text("Invalid form").WithStatus(http.StatusBadRequest))
	}
	email := r.PostForm.Get("email")
	user, found := accounts[email]
	if !found || subtle.ConstantTimeCompare([]byte(user.password), []byte(r.PostForm.Get("password"))) != 1 {
		return private(web.View("login", "Check your email and password.").WithStatus(http.StatusUnauthorized))
	}
	r.Session().Regenerate()
	r.Session().Put("lab_email", email)
	return private(web.Redirect("/").WithStatus(http.StatusSeeOther))
}

func logout(r *web.Request) *web.Response {
	r.Session().Invalidate()
	return private(web.Redirect("/login").WithStatus(http.StatusSeeOther))
}

type libraryView struct {
	BookSlug string
	Pages    []pageSummary
	Query    string
	Search   bool
}

func (data fixture) list(r *web.Request) *web.Response {
	return data.renderLibrary(r, "", false)
}

func (data fixture) search(r *web.Request) *web.Response {
	return data.renderLibrary(r, r.URL.Query().Get("q"), true)
}

func (data fixture) renderLibrary(r *web.Request, query string, search bool) *web.Response {
	role := signedInRole(r)
	if role == "" {
		return private(web.Redirect("/login").WithStatus(http.StatusSeeOther))
	}
	return private(web.View("library", libraryView{
		BookSlug: data.BookSlug,
		Pages:    data.visiblePages(role, query),
		Query:    query,
		Search:   search,
	}))
}

func (data fixture) pageIndex(r *web.Request) *web.Response {
	return data.renderSummaries(r, "")
}

func (data fixture) pageSearch(r *web.Request) *web.Response {
	return data.renderSummaries(r, r.URL.Query().Get("q"))
}

func (data fixture) renderSummaries(r *web.Request, query string) *web.Response {
	role := signedInRole(r)
	if role == "" {
		return private(web.JSON(map[string]string{"error": "authentication_required"}).WithStatus(http.StatusUnauthorized))
	}
	return private(web.JSON(map[string][]pageSummary{"pages": data.visiblePages(role, query)}))
}

func (data fixture) show(r *web.Request) *web.Response {
	role := signedInRole(r)
	if role == "" {
		return private(web.Redirect("/login").WithStatus(http.StatusSeeOther))
	}
	if r.PathValue("book") == data.BookSlug {
		for _, doc := range data.Pages {
			if doc.Slug == r.PathValue("slug") && canRead(role, doc) {
				return private(web.View("page", doc))
			}
		}
	}
	return private(web.Text("Page not found").WithStatus(http.StatusNotFound))
}
