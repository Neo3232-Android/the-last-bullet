using UnityEngine;
using UnityEngine.UI;
using TheLastBullet.Core;
using TheLastBullet.Data;

namespace TheLastBullet.UI
{
    /// <summary>
    /// Twin-stick touch input, hand-rolled. Left half of the screen = move
    /// stick, right half = aim/fire stick. Each stick anchors where the finger
    /// lands and tracks that finger until lift. Mouse input works in the
    /// Editor (left button = move, right button = aim) so the game can be
    /// played without a device.
    ///
    /// Built entirely in code (Canvas + two knob Images) — no serialized
    /// .inputactions asset, no prefab references — so the scene stays
    /// headless-safe and the first Actions build can't fail on a missing asset.
    /// PlayerController reads MoveInput / AimInput / Firing every FixedUpdate.
    /// </summary>
    public sealed class TwinStickInput : MonoBehaviour
    {
        public static TwinStickInput Instance { get; private set; }

        public Vector2 MoveInput { get; private set; }
        public Vector2 AimInput { get; private set; }
        public bool Firing { get; private set; }

        private const float StickRadiusPx = 90f;

        private Canvas _canvas;
        private Image _moveBase, _moveKnob, _aimBase, _aimKnob;
        private int _moveFingerId = -1;
        private int _aimFingerId = -1;
        private Vector2 _moveAnchor;
        private Vector2 _aimAnchor;
        private Vector2 _moveCurrent;
        private Vector2 _aimCurrent;

        // One shared circle sprite, generated at runtime: a bare UI Image
        // with no sprite renders as a solid SQUARE (the build-18 menu was
        // covered in gold/red/white squares for exactly this reason). The
        // sprite is a white disc with a soft edge; each stick Image tints
        // it with its own colour.
        private static Sprite _circleSprite;
        private static Sprite CircleSprite
        {
            get
            {
                if (_circleSprite != null) return _circleSprite;
                const int size = 128;
                var tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
                var pixels = new Color[size * size];
                float half = size / 2f;
                for (int y = 0; y < size; y++)
                {
                    for (int x = 0; x < size; x++)
                    {
                        float dx = (x + 0.5f - half) / half;
                        float dy = (y + 0.5f - half) / half;
                        float d = Mathf.Sqrt(dx * dx + dy * dy);
                        float a = d <= 0.88f ? 1f : d >= 1f ? 0f : 1f - (d - 0.88f) / 0.12f;
                        pixels[y * size + x] = new Color(1f, 1f, 1f, a);
                    }
                }
                tex.SetPixels(pixels);
                tex.Apply();
                _circleSprite = Sprite.Create(tex, new Rect(0f, 0f, size, size),
                    new Vector2(0.5f, 0.5f), 100f);
                return _circleSprite;
            }
        }

        private void Awake()
        {
            if (Instance != null && Instance != this) { Destroy(gameObject); return; }
            Instance = this;
            DontDestroyOnLoad(gameObject);
            BuildVisuals();
        }

        private void BuildVisuals()
        {
            var canvasGo = new GameObject("TwinStickCanvas");
            canvasGo.transform.SetParent(transform, false);
            _canvas = canvasGo.AddComponent<Canvas>();
            _canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            _canvas.sortingOrder = 10;
            var scaler = canvasGo.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(720, 1280);
            // Match width so the sticks are the same physical size on any
            // phone; the old default (800x600, match 0.5) blew them up ~2.7x
            // on a tall screen.
            scaler.matchWidthOrHeight = 0f;
            canvasGo.AddComponent<GraphicRaycaster>();

            _moveBase = MakeCircle(canvasGo.transform, new Color(1f, 1f, 1f, 0.10f), 220f);
            _moveKnob = MakeCircle(canvasGo.transform, new Color(1f, 0.84f, 0f, 0.55f), 110f);
            _aimBase = MakeCircle(canvasGo.transform, new Color(1f, 1f, 1f, 0.10f), 220f);
            _aimKnob = MakeCircle(canvasGo.transform, new Color(1f, 0.25f, 0.25f, 0.55f), 110f);
            // Hide ALL FOUR at build (the knobs used to start visible) and
            // take the whole canvas off screen until a run is actually
            // playing — no stick visual can possibly show in the menu.
            SetVisible(_moveBase, false); SetVisible(_aimBase, false);
            SetVisible(_moveKnob, false); SetVisible(_aimKnob, false);
            canvasGo.SetActive(false);
        }

        /// <summary>Hide every stick visual and take the whole stick canvas
        /// off screen. Called whenever the menu is shown, so no stick can
        /// ever linger there whatever state the run-start left behind.</summary>
        public void HideVisuals()
        {
            SetVisible(_moveBase, false); SetVisible(_aimBase, false);
            SetVisible(_moveKnob, false); SetVisible(_aimKnob, false);
            _moveFingerId = _aimFingerId = -1;
            MoveInput = Vector2.zero; AimInput = Vector2.zero; Firing = false;
            if (_canvas != null) _canvas.gameObject.SetActive(false);
        }

        private static Image MakeCircle(Transform parent, Color color, float size)
        {
            var go = new GameObject("Stick");
            go.transform.SetParent(parent, false);
            var img = go.AddComponent<Image>();
            img.sprite = CircleSprite;
            img.color = color;
            img.raycastTarget = false;
            var rt = img.rectTransform;
            rt.sizeDelta = new Vector2(size, size);
            rt.anchorMin = rt.anchorMax = new Vector2(0f, 0f);
            return img;
        }

        private static void SetVisible(Image img, bool visible)
        {
            if (img != null) img.gameObject.SetActive(visible);
        }

        private void Update()
        {
            var gm = GameManager.Instance;
            bool playing = gm != null && gm.State.Phase == GamePhase.Playing;
            if (!playing)
            {
                // Menu (or game over, or a half-started run): no stick
                // visual may show. HideVisuals also takes the whole stick
                // canvas off screen, so a stuck base/knob from a bad run
                // start can never linger over the menu.
                HideVisuals();
                return;
            }
            // A run is playing: make sure the stick canvas is back on.
            if (_canvas != null && !_canvas.gameObject.activeSelf)
                _canvas.gameObject.SetActive(true);

            // Touch input.
            foreach (var touch in Input.touches)
            {
                HandleTouch(touch.fingerId, touch.position, touch.phase);
            }

            // Mouse fallback (Editor / standalone): left = move, right = aim.
            if (Input.touches.Length == 0)
            {
                if (Input.GetMouseButtonDown(0)) BeginStick(true, Input.mousePosition);
                if (Input.GetMouseButtonDown(1)) BeginStick(false, Input.mousePosition);
                if (Input.GetMouseButton(0)) DragStick(true, Input.mousePosition);
                if (Input.GetMouseButton(1)) DragStick(false, Input.mousePosition);
                if (Input.GetMouseButtonUp(0)) EndStick(true);
                if (Input.GetMouseButtonUp(1)) EndStick(false);
            }

            UpdateVisuals();
        }

        private void HandleTouch(int fingerId, Vector2 pos, TouchPhase phase)
        {
            switch (phase)
            {
                case TouchPhase.Began:
                    BeginStick(pos.x < Screen.width / 2f, pos, fingerId);
                    break;
                case TouchPhase.Moved:
                case TouchPhase.Stationary:
                    if (fingerId == _moveFingerId) DragStick(true, pos);
                    else if (fingerId == _aimFingerId) DragStick(false, pos);
                    break;
                case TouchPhase.Ended:
                case TouchPhase.Canceled:
                    if (fingerId == _moveFingerId) EndStick(true);
                    else if (fingerId == _aimFingerId) EndStick(false);
                    break;
            }
        }

        private void BeginStick(bool isMove, Vector2 pos, int fingerId = -2)
        {
            if (isMove)
            {
                if (_moveFingerId != -1) return;
                _moveFingerId = fingerId;
                _moveAnchor = pos;
                _moveCurrent = pos;
                SetVisible(_moveBase, true);
            }
            else
            {
                if (_aimFingerId != -1) return;
                _aimFingerId = fingerId;
                _aimAnchor = pos;
                _aimCurrent = pos;
                SetVisible(_aimBase, true);
            }
        }

        private void DragStick(bool isMove, Vector2 pos)
        {
            if (isMove && _moveFingerId != -1)
            {
                _moveCurrent = pos;
                Vector2 delta = pos - _moveAnchor;
                if (delta.magnitude > StickRadiusPx) delta = delta.normalized * StickRadiusPx;
                MoveInput = delta / StickRadiusPx;
            }
            else if (!isMove && _aimFingerId != -1)
            {
                _aimCurrent = pos;
                Vector2 delta = pos - _aimAnchor;
                if (delta.magnitude > StickRadiusPx) delta = delta.normalized * StickRadiusPx;
                AimInput = delta / StickRadiusPx;
                Firing = true;
            }
        }

        private void EndStick(bool isMove)
        {
            if (isMove)
            {
                _moveFingerId = -1;
                MoveInput = Vector2.zero;
                SetVisible(_moveBase, false);
            }
            else
            {
                _aimFingerId = -1;
                AimInput = Vector2.zero;
                Firing = false;
                SetVisible(_aimBase, false);
            }
        }

        private void UpdateVisuals()
        {
            if (_moveFingerId != -1)
            {
                _moveBase.rectTransform.position = _moveAnchor;
                _moveKnob.rectTransform.position = _moveAnchor + MoveInput * StickRadiusPx;
                _moveKnob.gameObject.SetActive(true);
            }
            else _moveKnob.gameObject.SetActive(false);

            if (_aimFingerId != -1)
            {
                _aimBase.rectTransform.position = _aimAnchor;
                _aimKnob.rectTransform.position = _aimAnchor + AimInput * StickRadiusPx;
                _aimKnob.gameObject.SetActive(true);
            }
            else _aimKnob.gameObject.SetActive(false);
        }
    }
}
