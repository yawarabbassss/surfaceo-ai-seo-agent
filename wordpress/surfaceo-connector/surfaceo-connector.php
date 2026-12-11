<?php
/**
 * Plugin Name:       Surfaceo Connector
 * Plugin URI:        https://github.com/yawarabbassss/surfaceo-ai-seo-agent
 * Description:       Lets the Surfaceo AI SEO agent safely write SEO titles, meta descriptions, canonicals, Open Graph and JSON-LD through the REST API. Syncs with Yoast SEO and Rank Math when active.
 * Version:           1.0.0
 * Requires at least: 6.0
 * Requires PHP:      7.4
 * Author:            Yawar Abbas
 * Author URI:        https://yawarabbas.co
 * License:           MIT
 * Text Domain:       surfaceo-connector
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

final class Surfaceo_Connector {

	const VERSION = '1.0.0';

	/** meta key => [Yoast key, Rank Math key] */
	const SYNC = array(
		'_surfaceo_title'       => array( '_yoast_wpseo_title', 'rank_math_title' ),
		'_surfaceo_description' => array( '_yoast_wpseo_metadesc', 'rank_math_description' ),
		'_surfaceo_canonical'   => array( '_yoast_wpseo_canonical', 'rank_math_canonical_url' ),
	);

	public static function init() {
		add_action( 'init', array( __CLASS__, 'register_meta' ) );
		add_action( 'rest_api_init', array( __CLASS__, 'routes' ) );
		add_action( 'updated_post_meta', array( __CLASS__, 'sync' ), 10, 4 );
		add_action( 'added_post_meta', array( __CLASS__, 'sync' ), 10, 4 );
		add_action( 'wp_head', array( __CLASS__, 'head' ), 2 );
		add_filter( 'pre_get_document_title', array( __CLASS__, 'document_title' ), 20 );
	}

	public static function seo_plugin() {
		if ( defined( 'WPSEO_VERSION' ) ) {
			return 'yoast';
		}
		if ( defined( 'RANK_MATH_VERSION' ) ) {
			return 'rankmath';
		}
		return '';
	}

	public static function register_meta() {
		$types = get_post_types( array( 'public' => true ), 'names' );
		$keys  = array(
			'_surfaceo_title'       => 'sanitize_text_field',
			'_surfaceo_description' => 'sanitize_textarea_field',
			'_surfaceo_canonical'   => 'esc_url_raw',
			'_surfaceo_schema'      => array( __CLASS__, 'sanitize_json' ),
			'_surfaceo_og'          => array( __CLASS__, 'sanitize_json' ),
		);
		foreach ( $types as $type ) {
			foreach ( $keys as $key => $sanitize ) {
				register_post_meta(
					$type,
					$key,
					array(
						'type'              => 'string',
						'single'            => true,
						'show_in_rest'      => true,
						'sanitize_callback' => $sanitize,
						'auth_callback'     => function ( $allowed, $meta_key, $post_id ) {
							return current_user_can( 'edit_post', $post_id );
						},
					)
				);
			}
		}
	}

	/** Accept only valid JSON; strip anything that could close the script tag. */
	public static function sanitize_json( $value ) {
		if ( '' === $value || null === $value ) {
			return '';
		}
		$decoded = json_decode( wp_unslash( $value ), true );
		if ( null === $decoded ) {
			return '';
		}
		return wp_json_encode( $decoded, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_HEX_TAG );
	}

	public static function routes() {
		register_rest_route(
			'surfaceo/v1',
			'/status',
			array(
				'methods'             => 'GET',
				'permission_callback' => function () {
					return current_user_can( 'edit_posts' );
				},
				'callback'            => function () {
					return array(
						'connector'  => self::VERSION,
						'seo_plugin' => self::seo_plugin(),
						'wp'         => get_bloginfo( 'version' ),
					);
				},
			)
		);
	}

	/** Mirror Surfaceo values into the active SEO plugin so its UI and output stay the source of truth. */
	public static function sync( $meta_id, $post_id, $meta_key, $value ) {
		if ( ! isset( self::SYNC[ $meta_key ] ) ) {
			return;
		}
		$plugin = self::seo_plugin();
		if ( 'yoast' === $plugin ) {
			update_post_meta( $post_id, self::SYNC[ $meta_key ][0], $value );
		} elseif ( 'rankmath' === $plugin ) {
			update_post_meta( $post_id, self::SYNC[ $meta_key ][1], $value );
		}
	}

	public static function document_title( $title ) {
		if ( self::seo_plugin() || ! is_singular() ) {
			return $title;
		}
		$t = get_post_meta( get_queried_object_id(), '_surfaceo_title', true );
		return $t ? $t : $title;
	}

	public static function head() {
		if ( ! is_singular() && ! is_front_page() ) {
			return;
		}
		$id = get_queried_object_id();
		if ( ! $id ) {
			return;
		}
		if ( ! self::seo_plugin() ) {
			$desc = get_post_meta( $id, '_surfaceo_description', true );
			if ( $desc ) {
				echo '<meta name="description" content="' . esc_attr( $desc ) . '">' . "\n";
			}
			$canonical = get_post_meta( $id, '_surfaceo_canonical', true );
			if ( $canonical ) {
				// Core prints rel=canonical for singular posts; replace it with ours.
				remove_action( 'wp_head', 'rel_canonical' );
				echo '<link rel="canonical" href="' . esc_url( $canonical ) . '">' . "\n";
			}
			$og = json_decode( (string) get_post_meta( $id, '_surfaceo_og', true ), true );
			if ( is_array( $og ) ) {
				foreach ( $og as $prop => $content ) {
					if ( is_string( $content ) && 0 === strpos( $prop, 'og:' ) ) {
						echo '<meta property="' . esc_attr( $prop ) . '" content="' . esc_attr( $content ) . '">' . "\n";
					}
				}
			}
		}
		// JSON-LD is additive and safe alongside Yoast/Rank Math graphs.
		$schema = get_post_meta( $id, '_surfaceo_schema', true );
		if ( $schema && null !== json_decode( $schema ) ) {
			$decoded = json_decode( $schema, true );
			$items   = ( is_array( $decoded ) && isset( $decoded[0] ) ) ? $decoded : array( $decoded );
			foreach ( $items as $item ) {
				echo '<script type="application/ld+json">' . wp_json_encode( $item, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_HEX_TAG ) . "</script>\n";
			}
		}
	}
}

Surfaceo_Connector::init();
