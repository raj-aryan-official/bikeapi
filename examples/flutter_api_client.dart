// Example Flutter / Dart HTTP client using the standard `http` package.
// Add `http: ^1.2.0` to pubspec.yaml.

import 'dart:convert';
import 'package:http/http.dart' as http;

class BikeApiClient {
  BikeApiClient({this.baseUrl = 'http://10.0.2.2:3000'}); // 10.0.2.2 maps to localhost on Android Emulator

  final String baseUrl;

  Future<Map<String, dynamic>> getBikes({
    int page = 1,
    int limit = 20,
    int? minPrice,
    int? maxPrice,
    double? minCC,
    double? maxCC,
    String? brand,
    String? category,
    String sort = 'price',
    String order = 'asc',
  }) async {
    final queryParams = <String, String>{
      'page': '$page',
      'limit': '$limit',
      'sort': sort,
      'order': order,
      if (minPrice != null) 'minPrice': '$minPrice',
      if (maxPrice != null) 'maxPrice': '$maxPrice',
      if (minCC != null) 'minCC': '$minCC',
      if (maxCC != null) 'maxCC': '$maxCC',
      if (brand != null) 'brand': brand,
      if (category != null) 'category': category,
    };

    final uri = Uri.parse('$baseUrl/api/bikes').replace(queryParameters: queryParams);
    final response = await http.get(uri);

    if (response.statusCode != 200) {
      throw Exception('Failed to load bikes: ${response.statusCode} ${response.body}');
    }
    return jsonDecode(response.body) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> compareBikes(List<int> ids) async {
    final uri = Uri.parse('$baseUrl/api/bikes/compare').replace(
      queryParameters: {'ids': ids.join(',')},
    );
    final response = await http.get(uri);
    if (response.statusCode != 200) {
      throw Exception('Comparison failed: ${response.statusCode}');
    }
    return jsonDecode(response.body) as Map<String, dynamic>;
  }

  String resolveImageUrl(String? mainImage) {
    if (mainImage == null || mainImage.isEmpty) {
      return '$baseUrl/images/fallback-bike.svg';
    }
    return '$baseUrl$mainImage';
  }
}
