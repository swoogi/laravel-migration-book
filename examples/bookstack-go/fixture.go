package main

import (
	"encoding/json"
	"fmt"
	"os"
	"regexp"
	"slices"
	"strings"
)

type fixture struct {
	BookSlug string `json:"book_slug"`
	Pages    []page `json:"pages"`
}

type page struct {
	ID        int64    `json:"id"`
	Slug      string   `json:"slug"`
	Title     string   `json:"title"`
	Revision  int      `json:"revision"`
	Text      string   `json:"text"`
	ReadRoles []string `json:"read_roles"`
}

type pageSummary struct {
	ID       int64  `json:"id"`
	Slug     string `json:"slug"`
	Title    string `json:"title"`
	Revision int    `json:"revision"`
}

var slugPattern = regexp.MustCompile(`^[a-z0-9]+(?:-[a-z0-9]+)*$`)

func loadFixture(path string) (fixture, error) {
	var data fixture
	contents, err := os.ReadFile(path)
	if err != nil {
		return data, err
	}
	if err := json.Unmarshal(contents, &data); err != nil {
		return data, err
	}
	if !slugPattern.MatchString(data.BookSlug) || len(data.Pages) == 0 {
		return data, fmt.Errorf("fixture requires a valid book_slug and at least one page")
	}
	ids := map[int64]bool{}
	slugs := map[string]bool{}
	for _, doc := range data.Pages {
		if doc.ID < 1 || doc.Revision < 1 || doc.Title == "" || !slugPattern.MatchString(doc.Slug) {
			return data, fmt.Errorf("invalid fixture page ID, revision, title, or slug: %d", doc.ID)
		}
		if ids[doc.ID] || slugs[doc.Slug] {
			return data, fmt.Errorf("duplicate fixture page ID or slug: %d", doc.ID)
		}
		for _, role := range doc.ReadRoles {
			if role != "editor" && role != "reader" {
				return data, fmt.Errorf("unknown read role on page %d", doc.ID)
			}
		}
		ids[doc.ID], slugs[doc.Slug] = true, true
	}
	return data, nil
}

func canRead(role string, doc page) bool {
	return slices.Contains(doc.ReadRoles, role)
}

func (data fixture) visiblePages(role, query string) []pageSummary {
	results := make([]pageSummary, 0)
	term := strings.ToLower(strings.TrimSpace(query))
	for _, doc := range data.Pages {
		if canRead(role, doc) && strings.Contains(strings.ToLower(doc.Title+" "+doc.Text), term) {
			results = append(results, pageSummary{ID: doc.ID, Slug: doc.Slug, Title: doc.Title, Revision: doc.Revision})
		}
	}
	return results
}
