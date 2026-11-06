import 'package:flutter/material.dart';

import '../services/api_client.dart';
import '../services/auth_service.dart';
import 'create_contract_screen.dart';
import 'history_screen.dart';
import 'profile_screen.dart';
import 'upload_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({
    Key? key,
  }) : super(key: key);

  @override
  State<HomeScreen> createState() =>
      _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int _currentIndex = 0;

  final List<Widget> _screens = const [
    HomeContentTab(),
    HistoryScreen(),
    ProfileScreen(),
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: IndexedStack(
        index: _currentIndex,
        children: _screens,
      ),
      bottomNavigationBar:
          BottomNavigationBar(
        currentIndex: _currentIndex,
        selectedItemColor:
            const Color(0xFFD4A373),
        unselectedItemColor: Colors.grey,
        backgroundColor: Colors.white,
        type:
            BottomNavigationBarType.fixed,
        onTap: (index) {
          setState(() {
            _currentIndex = index;
          });
        },
        items: const [
          BottomNavigationBarItem(
            icon:
                Icon(Icons.home_outlined),
            activeIcon:
                Icon(Icons.home),
            label: 'Home',
          ),
          BottomNavigationBarItem(
            icon: Icon(
                Icons.history_outlined),
            activeIcon:
                Icon(Icons.history),
            label: 'History',
          ),
          BottomNavigationBarItem(
            icon: Icon(
                Icons.person_outline),
            activeIcon:
                Icon(Icons.person),
            label: 'Profile',
          ),
        ],
      ),
    );
  }
}

class HomeContentTab extends StatefulWidget {
  const HomeContentTab({
    Key? key,
  }) : super(key: key);

  @override
  State<HomeContentTab> createState() =>
      _HomeContentTabState();
}

class _HomeContentTabState
    extends State<HomeContentTab> {
  final AuthService _authService =
      AuthService();

  String _email = 'User';

  @override
  void initState() {
    super.initState();
    _loadCurrentUser();
  }

  Future<void> _loadCurrentUser() async {
    try {
      final user =
          await _authService.getCurrentUser();

      if (!mounted) {
        return;
      }

      setState(() {
        _email = user.email;
      });
    } on ApiException catch (error) {
      if (!mounted) {
        return;
      }

      if (error.statusCode == 401) {
        ApiClient.clearAccessToken();

        Navigator.of(context)
            .pushNamedAndRemoveUntil(
          '/',
          (route) => false,
        );
      }
    } catch (_) {
      // Không chặn Home nếu không lấy được profile.
    }
  }

  String _displayNameFromEmail(
    String email,
  ) {
    if (email == 'User' || email.isEmpty) {
      return 'User';
    }

    final localPart =
        email.split('@').first.trim();

    if (localPart.isEmpty) {
      return 'User';
    }

    return localPart;
  }

  @override
  Widget build(BuildContext context) {
    final displayName =
        _displayNameFromEmail(_email);

    return Scaffold(
      backgroundColor:
          const Color(0xFF151E32),
      body: SafeArea(
        child: Column(
          crossAxisAlignment:
              CrossAxisAlignment.start,
          children: [
            // Header chào hỏi.
            Padding(
              padding:
                  const EdgeInsets.all(20.0),
              child: Row(
                mainAxisAlignment:
                    MainAxisAlignment
                        .spaceBetween,
                children: [
                  Row(
                    children: [
                      Container(
                        padding:
                            const EdgeInsets.all(8),
                        decoration:
                            BoxDecoration(
                          color:
                              const Color(
                            0xFFD4A373,
                          ),
                          borderRadius:
                              BorderRadius
                                  .circular(10),
                        ),
                        child: const Icon(
                          Icons.check,
                          color:
                              Colors.white,
                          size: 20,
                        ),
                      ),
                      const SizedBox(
                        width: 12,
                      ),
                      Column(
                        crossAxisAlignment:
                            CrossAxisAlignment
                                .start,
                        children: [
                          Text(
                            'Hi, $displayName',
                            style:
                                const TextStyle(
                              color:
                                  Colors.white,
                              fontSize: 18,
                              fontWeight:
                                  FontWeight
                                      .bold,
                            ),
                          ),
                          const Text(
                            'Review your contracts',
                            style:
                                TextStyle(
                              color:
                                  Colors.grey,
                              fontSize: 12,
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                  const Icon(
                    Icons
                        .notifications_outlined,
                    color: Colors.white,
                  ),
                ],
              ),
            ),

            // Thân trang chủ.
            Expanded(
              child: Container(
                width: double.infinity,
                padding:
                    const EdgeInsets.all(
                  20.0,
                ),
                decoration:
                    const BoxDecoration(
                  color:
                      Color(0xFFF7F5F0),
                  borderRadius:
                      BorderRadius.only(
                    topLeft:
                        Radius.circular(30),
                    topRight:
                        Radius.circular(30),
                  ),
                ),
                child:
                    SingleChildScrollView(
                  child: Column(
                    crossAxisAlignment:
                        CrossAxisAlignment
                            .start,
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child:
                                GestureDetector(
                              onTap: () {
                                Navigator.push(
                                  context,
                                  MaterialPageRoute(
                                    builder:
                                        (context) =>
                                            const UploadScreen(),
                                  ),
                                );
                              },
                              child:
                                  _buildActionCard(
                                icon:
                                    Icons.add,
                                title:
                                    'New scan',
                                subtitle:
                                    'Upload or photograph a contract',
                              ),
                            ),
                          ),
                          const SizedBox(
                            width: 16,
                          ),
                          Expanded(
                            child:
                                GestureDetector(
                              onTap: () {
                                Navigator.push(
                                  context,
                                  MaterialPageRoute(
                                    builder:
                                        (context) =>
                                            const CreateContractScreen(),
                                  ),
                                );
                              },
                              child:
                                  _buildActionCard(
                                icon: Icons
                                    .description_outlined,
                                title:
                                    'Create contract',
                                subtitle:
                                    'Fill a template, export or analyze',
                              ),
                            ),
                          ),
                        ],
                      ),

                      const SizedBox(
                        height: 24,
                      ),

                      const Text(
                        'Recent',
                        style:
                            TextStyle(
                          fontSize: 16,
                          fontWeight:
                              FontWeight
                                  .bold,
                          color: Color(
                              0xFF151E32),
                        ),
                      ),

                      const SizedBox(
                        height: 12,
                      ),

                      const Center(
                        child: Padding(
                          padding:
                              EdgeInsets
                                  .symmetric(
                            vertical: 40,
                          ),
                          child: Text(
                            'Chưa có hợp đồng gần đây.',
                            style:
                                TextStyle(
                              color:
                                  Colors.grey,
                              fontSize:
                                  13,
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildActionCard({
    required IconData icon,
    required String title,
    required String subtitle,
  }) {
    return Container(
      padding:
          const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius:
            BorderRadius.circular(16),
        border: Border.all(
          color:
              const Color(0xFFE5E0D5),
        ),
      ),
      child: Column(
        crossAxisAlignment:
            CrossAxisAlignment.start,
        children: [
          Container(
            padding:
                const EdgeInsets.all(8),
            decoration:
                BoxDecoration(
              color:
                  const Color(0xFFF7F5F0),
              borderRadius:
                  BorderRadius.circular(8),
            ),
            child: Icon(
              icon,
              color:
                  const Color(0xFFD4A373),
            ),
          ),
          const SizedBox(
            height: 12,
          ),
          Text(
            title,
            style:
                const TextStyle(
              fontWeight:
                  FontWeight.bold,
              fontSize: 15,
              color:
                  Color(0xFF151E32),
            ),
          ),
          const SizedBox(
            height: 4,
          ),
          Text(
            subtitle,
            style:
                const TextStyle(
              color: Colors.grey,
              fontSize: 11,
            ),
          ),
        ],
      ),
    );
  }
}