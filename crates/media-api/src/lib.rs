//! Audio worker wire types. No player state or renderer dependencies.
use serde::{Deserialize, Serialize};
pub type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
#[derive(Clone, Serialize, Deserialize, Default, Debug, PartialEq)]
#[serde(default)]
pub struct Track {
    pub path: String,
    pub title: String,
    pub artist: String,
    pub album: String,
    pub seconds: f32,
    pub stamp: u64,
    #[serde(default)]
    pub embedded: Option<bool>,
    #[serde(default)]
    pub sidecar: bool,
    #[serde(default)]
    pub offline: bool,
}
