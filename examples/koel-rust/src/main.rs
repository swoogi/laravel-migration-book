use std::process::ExitCode;

use laravel::Application;
use laravel::http::File;
use laravel::view::Html;

fn main() -> ExitCode {
    Application::configure()
        .with_routing(|routing, _| {
            routing.routes(|route| {
                route.get("/", player);
                route.get("/play", play);
            });
        })
        .run()
}

async fn player() -> Html {
    Html::raw(include_str!("../player.html"))
}

async fn play() -> File {
    File::new("storage/tone.wav").content_type("audio/wav")
}
