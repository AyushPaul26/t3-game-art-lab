// node runtime_pose.cjs RUNTIME.js SKELETON.json CLIP FPS
// Prints world vertices, color and draw order per frame from the official runtime, for test_runtime.py.
const fs = require("fs"), vm = require("vm");
const [runtime, file, clip, fps] = process.argv.slice(2);
vm.runInThisContext(fs.readFileSync(runtime, "utf8") + "\nglobalThis.spine = spine;");
const json = JSON.parse(fs.readFileSync(file, "utf8"));
// One fake full-size region per attachment: only geometry is read here.
const pages = Object.values(json.skins[0].attachments).flatMap(items => Object.entries(items))
  .map(([name, item]) => `${name}.png\nsize: ${item.width}, ${item.height}\n${name}\nbounds: 0, 0, ${item.width}, ${item.height}\n`);
const atlas = new spine.TextureAtlas(pages.join("\n"));
const data = new spine.SkeletonJson(new spine.AtlasAttachmentLoader(atlas)).readSkeletonData(json);
const animation = data.findAnimation(clip), out = [];
for (let i = 0, n = Math.round(animation.duration * fps); i <= n; i++) {
  const skeleton = new spine.Skeleton(data);
  skeleton.setToSetupPose();
  animation.apply(skeleton, 0, i / fps + 1e-4, false, [], 1, spine.MixBlend.setup, spine.MixDirection.mixIn);
  skeleton.updateWorldTransform(spine.Physics.reset);
  const frame = {};
  skeleton.drawOrder.forEach((slot, rank) => {
    const item = slot.getAttachment(), points = [];
    if (item instanceof spine.RegionAttachment) item.computeWorldVertices(slot, points, 0, 2);
    else item.computeWorldVertices(slot, 0, item.worldVerticesLength, points, 0, 2);
    frame[slot.data.name] = { rank, points, color: [slot.color.r, slot.color.g, slot.color.b, slot.color.a] };
  });
  out.push(frame);
}
process.stdout.write(JSON.stringify(out));
