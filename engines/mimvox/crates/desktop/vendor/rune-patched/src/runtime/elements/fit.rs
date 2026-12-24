use super::*;

/// PATCH: a drawn text and the room it has (`Runtime::text_fits`).
#[derive(Clone, Debug)]
pub struct TextFit {
    pub path: String,
    pub text: String,
    /// Its laid-out box.
    pub target: [f32; 4],
    /// The box less its padding and border: where the text draws.
    pub inner: [f32; 4],
    /// The whole text's width (trailing spaces aside) and height as shaped.
    pub ink: [f32; 2],
    /// Cut with an ellipsis (`El::truncate` and its kin).
    pub elided: bool,
    /// What its ancestors' clips leave of the window.
    pub clip: [f32; 4],
    /// The nearest ancestor that draws a box, below any scroll viewport.
    pub boxed: Option<[f32; 4]>,
    /// Its ancestors' boxes in common, up to the nearest scroll viewport.
    pub room: Option<[f32; 4]>,
    /// What the scroll viewports around it leave in view; they may hide it on purpose.
    pub scroll_view: Option<[f32; 4]>,
    /// An editable field, whose text scrolls inside it.
    pub editable: bool,
}

impl RuntimeCore {
    /// PATCH: every drawn text with the room it has, rects `[x0, y0, x1, y1]` in window points.
    pub fn text_fits(&self) -> Vec<TextFit> {
        let s = self.env.scale;
        let infos = self.elements();
        let by_path: std::collections::HashMap<&str, &super::ElementInfo> = infos.iter().map(|e| (e.path.as_ref(), e)).collect();
        let nodes = &self.tree.nodes;
        let boxed = |n: &Node| {
            let v = &n.vis;
            v.fill.a > 0.0 || (v.border_width() > 0.0 && v.border().a > 0.0) || n.material.is_some() || !v.shadows.is_empty()
        };
        let meet = |a: [f32; 4], b: [f32; 4]| [a[0].max(b[0]), a[1].max(b[1]), a[2].min(b[2]), a[3].min(b[3])];
        nodes.iter().filter_map(|n| {
            let spec = n.text.as_ref()?;
            let laid = n.text_layout.as_ref()?;
            let path = n.path.to_string();
            let info = by_path.get(path.as_str())?;
            let content = spec.content.to_string();
            if info.exiting || info.opacity < 0.01 || content.trim().is_empty() {
                return None;
            }
            let up = || std::iter::successors(n.parent, |&p| nodes[p].parent);
            if up().any(|p| by_path.get(nodes[p].path.to_string().as_str()).is_none_or(|e| e.opacity < 0.01)) {
                return None;
            }
            let t = n.target;
            let inset = n.inset;
            Some(TextFit {
                text: content,
                target: t,
                inner: [t[0] + inset[0], t[1] + inset[1], t[2] - inset[2], t[3] - inset[3]],
                ink: [laid.view().width() / s, laid.view().height() / s],
                elided: n.elided.is_some(),
                clip: self.screen_clip_of_parent(n.parent).map(|c| c / s),
                boxed: up().take_while(|&p| nodes[p].scroll.is_none()).find(|&p| boxed(&nodes[p])).map(|p| nodes[p].target),
                room: up().take_while(|&p| nodes[p].scroll.is_none()).map(|p| nodes[p].target).reduce(meet),
                scroll_view: up().filter(|&p| nodes[p].scroll.is_some()).map(|p| nodes[p].target).reduce(meet),
                editable: n.input.is_some(),
                path,
            })
        }).collect()
    }
}
